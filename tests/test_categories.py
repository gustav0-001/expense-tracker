import pytest

from app.services.category import (
    CategoryAlreadyExistsError,
    create_category,
    delete_category,
    get_categories,
    get_category,
    update_category
)
from app.services.user import create_user


def make_user(db, login='ivan'):
    return create_user(db, login, "12345678")


def test_create_category(db):
    user = make_user(db)

    category = create_category(db, user.id, "Food")

    assert category.id is not None
    assert category.name == "Food"
    assert category.user_id == user.id


def test_create_category_duplicate_other_case(db):
    """
    Нельзя создать категорию, название которой уже используется. Даже с другим регистром
    """
    user = make_user(db)

    create_category(db, user.id, "Food")

    with pytest.raises(CategoryAlreadyExistsError):
        create_category(db, user.id, "food")


def test_same_name_for_different_user(db):
    us1 = make_user(db, "ivan")
    us2 = make_user(db, "anna")

    cat1 = create_category(db, us1.id, "Food")
    cat2 = create_category(db, us2.id, "Food")
    assert cat1.id != cat2.id


def test_get_categories_returns_only_own(db):
    us1 = make_user(db, "ivan")
    us2 = make_user(db, "anna")

    create_category(db, us1.id, "Food")
    create_category(db, us1.id, "Taxi")

    create_category(db, us2.id, "Rent")

    assert [x.name for x in get_categories(db, us1.id)] == ["Food", "Taxi"]


def test_get_category_of_other_user_is_none(db):
    us1 = make_user(db, "ivan")
    us2 = make_user(db, "anna")

    category = create_category(db, us1.id, "Food")

    assert get_category(db, us1.id, category.id) is not None
    result = get_category(db, us2.id, category.id)
    assert result is None


def test_update_category_renames(db):
    user = make_user(db)
    category = create_category(db, user.id, "Food")
    updated = update_category(db, user.id, category.id, "Groceries")

    assert updated is not None
    assert updated.name == "Groceries"

    missing = update_category(db, user.id, 99999, "X")
    assert missing is None


def test_update_category_to_existing_name_raises(db):
    """
    Нельзя переименовать категорию, если новое название уже занято, даже если буквы другого регистра
    """
    user = make_user(db)
    create_category(db, user.id, "Food")
    taxi = create_category(db, user.id, "Taxi")

    with pytest.raises(CategoryAlreadyExistsError):
        update_category(db, user.id, taxi.id, "food")


def test_update_category_to_change_case_of_own_name(db):
    """
    Категорию можно переименовать используя то же название, но с другим регистром
    """
    user = make_user(db)
    category = create_category(db, user.id, "food")
    updated = update_category(db, user.id, category.id, "Food")

    assert updated is not None
    assert updated.name == "Food"


def test_delete_category(db):
    user = make_user(db)
    category = create_category(db, user.id, "Food")
    category_id = category.id

    assert delete_category(db, user.id, category.id) is True
    assert get_category(db, user.id, category_id) is None
    assert delete_category(db, user.id, category_id) is False