
from src.client.integration import record_recommendation_click

result = record_recommendation_click(
    user_id="user_001",
    movie_id="movie_003",
    recommendation_method="collaborative"
)

print("\nRecommendation click result:\n")

for key, value in result.items():
    print(f"{key}: {value}")

