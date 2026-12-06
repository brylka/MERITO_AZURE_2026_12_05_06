"""Historia rozmów w Azure Cosmos DB zamiast słownika w pamięci serwera.

Jedna rozmowa to jeden dokument JSON w kontenerze "conversations":
{"id": "<identyfikator rozmowy>", "messages": [{"role": "user", "content": "..."}, ...]}
"""
import os
from functools import lru_cache

from azure.cosmos import ContainerProxy, CosmosClient, PartitionKey, exceptions

DATABASE_NAME = "czatbot"
CONTAINER_NAME = "conversations"


@lru_cache
def get_container() -> ContainerProxy:
    # Połączenie tworzymy raz, przy pierwszym użyciu (lru_cache zapamiętuje wynik).
    client = CosmosClient(os.environ["COSMOS_ENDPOINT"], credential=os.environ["COSMOS_KEY"])
    # Baza i kontener powstaną przy pierwszym uruchomieniu, potem są tylko odczytywane.
    database = client.create_database_if_not_exists(id=DATABASE_NAME)
    return database.create_container_if_not_exists(
        id=CONTAINER_NAME,
        partition_key=PartitionKey(path="/id"),  # każda rozmowa to osobna partycja
        offer_throughput=400,  # 400 RU/s mieści się w darmowych 1000 RU/s
    )


def load_history(conversation_id: str) -> list[dict]:
    """Zwraca wiadomości rozmowy albo pustą listę, jeśli rozmowy jeszcze nie ma."""
    try:
        item = get_container().read_item(item=conversation_id, partition_key=conversation_id)
    except exceptions.CosmosResourceNotFoundError:
        return []
    return item["messages"]


def save_history(conversation_id: str, messages: list[dict]) -> None:
    """Zapisuje całą rozmowę: tworzy dokument albo nadpisuje istniejący (upsert)."""
    get_container().upsert_item({"id": conversation_id, "messages": messages})


def delete_history(conversation_id: str) -> None:
    """Usuwa rozmowę (przycisk "Nowa rozmowa")."""
    try:
        get_container().delete_item(item=conversation_id, partition_key=conversation_id)
    except exceptions.CosmosResourceNotFoundError:
        pass
