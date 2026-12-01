
from src.client.integration import update_title_list_integrated

result = update_title_list_integrated(
    user_id="user_001",
    movie_id="movie_002",
    list_type="watchlist",
    action="add"
)

print("\nWatchlist addition integration result:")

for key, value in result.items():
    print(f"{key}: {value}")

