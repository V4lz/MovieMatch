
from src.client.integration import get_recommendations_integrated

recommendations = get_recommendations_integrated(
    user_id="user_001"
)

print("\nIntegrated recommendations:\n")

for movie in recommendations:
    print("Movie:", movie["title_name"])
    print("ID:", movie["movie_id"])
    print("Description:", movie["description"])
    print("Genres:", movie["genres"])
    print("Similar users:", movie["similar_user_count"])
    print("Content type:", movie["content_type"])
    print("-" * 40)

