from fastmcp import FastMCP
import tools

mcp = FastMCP("News Summary Local Server")


@mcp.tool()
def fetch_rss(url: str) -> str:
    """
    Fetches news items from a given RSS feed URL.
    Returns a JSON string containing a list of dictionaries with 'title', 'summary', 'link', and 'published' keys.
    """
    return tools.fetch_rss(url)


@mcp.tool()
def search_news(query: str) -> str:
    """
    Searches the web for news related to the query.
    Returns a JSON string of news articles.
    """
    return tools.search_news(query)


@mcp.tool()
def get_user_preferences() -> str:
    """
    Retrieves the user's news preferences (region and personal interest tags).
    Returns a JSON string.
    """
    return tools.get_user_preferences()


@mcp.tool()
def save_user_preferences(region: str, interests: list[str]) -> str:
    """
    Saves the user's news preferences (region and interest tags).
    Returns a JSON status string.
    """
    return tools.save_user_preferences(region, interests)


@mcp.tool()
def get_bookmarks() -> str:
    """
    Retrieves all news cards bookmarked by the user.
    Returns a JSON string.
    """
    return tools.get_bookmarks()


@mcp.tool()
def save_bookmark(
    card_id: str, title: str, summary: str, url: str, category: str
) -> str:
    """
    Bookmarks a news card for reading later.
    Returns a JSON status string.
    """
    return tools.save_bookmark(card_id, title, summary, url, category)


if __name__ == "__main__":
    mcp.run()
