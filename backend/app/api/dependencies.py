from functools import cache

import anthropic

from app.config import anthropic_api_key, database_url
from app.database import PostgresRunStore
from app.llm.claude import ClaudeReader


@cache
def get_store() -> PostgresRunStore:
    return PostgresRunStore(database_url())


@cache
def get_reader() -> ClaudeReader:
    return ClaudeReader(anthropic.Anthropic(api_key=anthropic_api_key()))
