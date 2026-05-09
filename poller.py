import logging
import feedparser

logger = logging.getLogger(__name__)

_RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
_MAX_FEED_VIDEOS = 3


def fetch_new_videos(channel_id: str, state) -> list[dict]:
    url = _RSS_URL.format(channel_id=channel_id)
    feed = feedparser.parse(url)

    if feed.bozo and not feed.entries:
        logger.warning(
            "RSS fetch failed for channel %s: %s",
            channel_id,
            feed.bozo_exception,
        )
        return []

    new_videos = []
    for entry in feed.entries[:_MAX_FEED_VIDEOS]:
        video_id = entry.yt_videoid
        if not state.is_processed(video_id):
            new_videos.append({
                "video_id": video_id,
                "title": entry.title,
                "published": entry.published,
                "url": entry.link,
            })

    return new_videos
