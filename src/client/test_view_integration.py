
from src.client.integration import view_title_integrated

result = view_title_integrated(
    user_id="user_001",
    movie_id="movie_001"
)

print("\nMovie view integration result:")

for key, value in result.items():
    print(f"{key}: {value}")

