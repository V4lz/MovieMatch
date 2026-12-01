
import pytest

from src.client.integration import save_rating_integrated


@pytest.mark.parametrize("rating", [0, 6, 4.5, "4", True])
def test_save_rating_rejects_invalid_values(rating):
    with pytest.raises(
        ValueError,
        match="Rating must be an integer from 1 to 5"
    ):
        save_rating_integrated(
            user_id="user_001",
            movie_id="movie_001",
            rating=rating
        )


from src.client.integration import (
    update_title_list_integrated,
    record_recommendation_click,
)


@pytest.mark.parametrize("list_type", ["invalid", "", "watchlists"])
def test_update_title_list_rejects_invalid_list_type(list_type):
    with pytest.raises(
        ValueError,
        match="List type must be favorite or watchlist"
    ):
        update_title_list_integrated(
            user_id="user_001",
            movie_id="movie_002",
            list_type=list_type,
            action="add"
        )


@pytest.mark.parametrize("action", ["update", "", "delete"])
def test_update_title_list_rejects_invalid_action(action):
    with pytest.raises(
        ValueError,
        match="Action must be add or remove"
    ):
        update_title_list_integrated(
            user_id="user_001",
            movie_id="movie_002",
            list_type="favorite",
            action=action
        )


def test_recommendation_click_rejects_invalid_method():
    with pytest.raises(
        ValueError,
        match="Invalid recommendation method"
    ):
        record_recommendation_click(
            user_id="user_001",
            movie_id="movie_003",
            recommendation_method="invalid"
        )
