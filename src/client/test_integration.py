
from integration import save_rating_integrated

result = save_rating_integrated(
    user_id="user_001",
    movie_id="movie_001",
    rating=4,
    review="Updated rating from integration test."
)

print("\nIntegration test result:")
for key, value in result.items():
    print(f"{key}: {value}")
