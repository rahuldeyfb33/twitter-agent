"""
twitter_tool.py
Handles fetching tweets via:
  - twikit  (recommended, free, uses your account cookies — no API keys needed)
  - tweepy  (official API, requires paid Twitter developer account)
"""

import asyncio
import json
import os
from datetime import datetime
from typing import Any, Optional
from pathlib import Path

from langchain.tools import BaseTool
from pydantic import BaseModel, Field, field_validator


COOKIES_FILE = Path(__file__).parent.parent / "config" / "twitter_cookies.json"


# ---------------------------------------------------------------------------
# twikit-based fetcher (recommended)
# ---------------------------------------------------------------------------

async def _fetch_with_twikit(credentials: dict, count: int, ignore_retweets: bool) -> list[dict]:
    """
    Uses twikit to scrape your Twitter timeline without API keys.
    On first run it logs in and saves cookies; subsequent runs reuse cookies.
    """
    import logging
    logger = logging.getLogger(__name__)

    # Ensure count is an integer
    try:
        count = int(count)
    except (ValueError, TypeError):
        logger.warning(f"count was not an integer: {count} (type: {type(count).__name__}), defaulting to 200")
        count = 200

    logger.debug(f"_fetch_with_twikit: count={count} (type: {type(count).__name__})")

    try:
        from twikit import Client
    except ImportError:
        raise ImportError("twikit not installed. Run: pip install twikit")

    client = Client("en-US")

    # Reuse saved cookies if available (avoids repeated logins / captchas)
    if COOKIES_FILE.exists():
        client.load_cookies(str(COOKIES_FILE))
    else:
        await client.login(
            auth_info_1=credentials["username"],
            auth_info_2=credentials["email"],
            password=credentials["password"],
        )
        COOKIES_FILE.parent.mkdir(exist_ok=True)
        client.save_cookies(str(COOKIES_FILE))

    tweets = []
    fetched = 0
    timeline = await client.get_timeline(count=min(count, 20))  # twikit paginates in batches

    while fetched < count:
        for tweet in timeline:
            if ignore_retweets and tweet.retweeted_tweet:
                continue
            tweets.append({
                "id": tweet.id,
                "author": tweet.user.screen_name,
                "author_name": tweet.user.name,
                "text": tweet.full_text or tweet.text,
                "likes": tweet.favorite_count or 0,
                "retweets": tweet.retweet_count or 0,
                "created_at": str(tweet.created_at),
                "is_retweet": bool(tweet.retweeted_tweet),
                "url": f"https://twitter.com/{tweet.user.screen_name}/status/{tweet.id}",
            })
            fetched += 1
            if fetched >= count:
                break

        if fetched >= count:
            break
        if not hasattr(timeline, 'next') or not timeline.next:
            break
        try:
            timeline = await timeline.next()
        except Exception:
            break

    return tweets[:count]


# ---------------------------------------------------------------------------
# tweepy-based fetcher (official API fallback)
# ---------------------------------------------------------------------------

def _fetch_with_tweepy(api_keys: dict, count: int, ignore_retweets: bool) -> list[dict]:
    import logging
    logger = logging.getLogger(__name__)

    # Ensure count is an integer
    try:
        count = int(count)
    except (ValueError, TypeError):
        logger.warning(f"count was not an integer: {count} (type: {type(count).__name__}), defaulting to 200")
        count = 200

    logger.debug(f"_fetch_with_tweepy: count={count} (type: {type(count).__name__})")

    try:
        import tweepy
    except ImportError:
        raise ImportError("tweepy not installed. Run: pip install tweepy")

    client = tweepy.Client(
        bearer_token=api_keys.get("bearer_token"),
        consumer_key=api_keys.get("api_key"),
        consumer_secret=api_keys.get("api_secret"),
        access_token=api_keys.get("access_token"),
        access_token_secret=api_keys.get("access_token_secret"),
    )

    # Get authenticated user's home timeline
    response = client.get_home_timeline(
        max_results=min(count, 100),
        tweet_fields=["created_at", "public_metrics", "author_id", "text"],
        user_fields=["username", "name"],
        expansions=["author_id"],
    )

    user_map = {}
    if response.includes and "users" in response.includes:
        for user in response.includes["users"]:
            user_map[user.id] = user

    tweets = []
    if response.data:
        for tweet in response.data:
            user = user_map.get(tweet.author_id)
            metrics = tweet.public_metrics or {}
            tweets.append({
                "id": str(tweet.id),
                "author": user.username if user else "unknown",
                "author_name": user.name if user else "Unknown",
                "text": tweet.text,
                "likes": metrics.get("like_count", 0),
                "retweets": metrics.get("retweet_count", 0),
                "created_at": str(tweet.created_at),
                "is_retweet": tweet.text.startswith("RT @"),
                "url": f"https://twitter.com/i/web/status/{tweet.id}",
            })

    return tweets[:count]


# ---------------------------------------------------------------------------
# LangChain Tool wrapper
# ---------------------------------------------------------------------------

class FetchTweetsInput(BaseModel):
    count: int = Field(default=200, description="Number of tweets to fetch")

    @field_validator('count', mode='before')
    @classmethod
    def parse_count(cls, v):
        """Parse count from various input formats"""
        if v is None or v == '':
            return 200
        if isinstance(v, str):
            try:
                # Try to parse as JSON first
                parsed = json.loads(v)
                if isinstance(parsed, dict):
                    return parsed.get('count', 200)
                return int(parsed)
            except (json.JSONDecodeError, ValueError):
                # Try direct int conversion
                try:
                    return int(v)
                except ValueError:
                    return 200
        return v

    class Config:
        # Allow population from both dict and strings
        str_strip_whitespace = True


class FetchTimelineTool(BaseTool):
    name: str = "fetch_twitter_timeline"
    description: str = (
        "Fetches tweets from the authenticated user's Twitter/X home timeline. "
        "Returns a list of tweets with author, text, likes, retweets, and URL."
    )
    args_schema: type[BaseModel] = FetchTweetsInput

    # Config injected at construction time
    config: dict = Field(default_factory=dict)

    def invoke(self, tool_input: dict | str | Any, *args: Any, **kwargs: Any) -> str:
        """Override invoke to handle JSON string input before Pydantic validation."""
        # Parse tool_input if it's a JSON string
        if isinstance(tool_input, str):
            try:
                tool_input = json.loads(tool_input)
            except (json.JSONDecodeError, ValueError):
                tool_input = {}

        # Ensure tool_input is a dict
        if not isinstance(tool_input, dict):
            tool_input = {}

        # Use default count if not provided
        count = tool_input.get("count", 200)
        if isinstance(count, str):
            try:
                count = int(count)
            except ValueError:
                count = 200

        return self._run(count=count)

    def _run(self, count: int = 200) -> str:
        return asyncio.run(self._arun(count=count))

    async def _arun(self, count: int = 200) -> str:
        import logging
        logger = logging.getLogger(__name__)

        try:
            cfg = self.config
            logger.debug(f"Config keys: {cfg.keys()}")

            method = cfg.get("twitter_method", "twikit")
            logger.debug(f"Twitter method: {method}")

            ignore_rt = cfg.get("preferences", {}).get("ignore_retweets", False)
            logger.debug(f"Ignore retweets: {ignore_rt}")

            if method == "twikit":
                creds = cfg.get("twitter_credentials", {})
                logger.debug("Fetching tweets with twikit...")
                tweets = await _fetch_with_twikit(creds, count, ignore_rt)
            elif method == "tweepy":
                api_keys = cfg.get("twitter_api_keys", {})
                logger.debug("Fetching tweets with tweepy...")
                tweets = _fetch_with_tweepy(api_keys, count, ignore_rt)
            else:
                raise ValueError(f"Unknown twitter_method: {method}")

            logger.debug(f"Fetched {len(tweets)} tweets")
            logger.debug(f"First tweet: {tweets[0] if tweets else 'No tweets'}")

            # Apply engagement filter with type safety
            min_eng = cfg.get("preferences", {}).get("min_engagement", 0)
            logger.debug(f"min_engagement raw value: {min_eng} (type: {type(min_eng).__name__})")

            try:
                min_eng = int(min_eng)
            except (ValueError, TypeError) as e:
                logger.warning(f"Failed to convert min_eng to int: {e}")
                min_eng = 0

            logger.debug(f"min_engagement after conversion: {min_eng} (type: {type(min_eng).__name__})")

            if min_eng > 0:
                logger.debug(f"Filtering tweets with min engagement: {min_eng}")
                filtered_tweets = []
                for idx, t in enumerate(tweets):
                    try:
                        # Ensure likes and retweets are integers
                        likes = int(t.get("likes", 0)) if t.get("likes") else 0
                        retweets = int(t.get("retweets", 0)) if t.get("retweets") else 0
                        logger.debug(f"Tweet {idx}: likes={likes} (type: {type(likes).__name__}), retweets={retweets} (type: {type(retweets).__name__})")
                        if (likes + retweets) >= min_eng or t.get("is_retweet"):
                            filtered_tweets.append(t)
                    except Exception as e:
                        logger.error(f"Error filtering tweet {idx}: {e}")
                        raise
                tweets = filtered_tweets
                logger.debug(f"Filtered to {len(tweets)} tweets")

            result = json.dumps(tweets, ensure_ascii=False, indent=2)
            logger.debug(f"JSON result length: {len(result)}")
            return result
        except Exception as e:
            logger.error(f"Error in _arun: {e}", exc_info=True)
            raise
