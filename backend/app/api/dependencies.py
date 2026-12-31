from functools import cache

import anthropic
import httpx

from app.config import anthropic_api_key, database_url, rag_headers, rag_url
from app.database import PostgresRunStore
from app.documents.texts import DocumentTexts
from app.law_search import LawSearch
from app.llm.chat import ClaudeChat
from app.llm.claude import ClaudeReader, ClaudeVerifier


@cache
def get_store() -> PostgresRunStore:
    return PostgresRunStore(database_url())


@cache
def get_document_texts() -> DocumentTexts:
    return DocumentTexts()


@cache
def get_reader() -> ClaudeReader:
    return ClaudeReader(anthropic.Anthropic(api_key=anthropic_api_key()))


@cache
def get_verifier() -> ClaudeVerifier:
    return ClaudeVerifier(anthropic.Anthropic(api_key=anthropic_api_key()))


@cache
def get_chat() -> ClaudeChat:
    # The user is waiting, so give up sooner than the ten minutes of the SDK
    return ClaudeChat(anthropic.Anthropic(api_key=anthropic_api_key(), timeout=120))


@cache
def get_law_search() -> LawSearch:
    return LawSearch(httpx.Client(base_url=rag_url(), headers=rag_headers(), timeout=20))
