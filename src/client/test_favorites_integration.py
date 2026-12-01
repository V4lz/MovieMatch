
from src.client.integration import update_title_list_integrated

result = update_title_list_integrated(
    user_id="user_001",
    movie_id="movie_002",
    list_type="favorite",
    action="add"
)

print("\nFavorite list integration result:")

for key, value in result.items():
    print(f"{key}: {value}")

