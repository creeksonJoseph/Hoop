import asyncio

from api.routers import wingman


class FakeAcquire:
    def __init__(self, conn):
        self.conn = conn

    async def __aenter__(self):
        return self.conn

    async def __aexit__(self, exc_type, exc, tb):
        return False


class FakePool:
    def __init__(self, conn):
        self.conn = conn
        self.acquire_count = 0

    def acquire(self):
        self.acquire_count += 1
        return FakeAcquire(self.conn)


def test_wingman_messages_reuses_one_connection_and_conversation(monkeypatch):
    conn = object()
    pool = FakePool(conn)
    session = {"access_level": "read", "ig_username": "sample_user", "user_id": 4}
    conversation = {
        "conversation_id": "conversation-1",
        "participant_name": "Sample User",
        "profile_pic_url": "https://example.com/avatar.png",
    }
    messages = [{"id": "message-1", "conversation_id": "conversation-1"}]
    calls = {"session": 0, "conversation": 0, "messages": 0}

    async def get_pool():
        return pool

    async def get_session_by_token(received_conn, token):
        assert received_conn is conn
        assert token == "session-token"
        calls["session"] += 1
        return session

    async def get_conversation_by_participant(received_conn, username):
        assert received_conn is conn
        assert username == "sample_user"
        calls["conversation"] += 1
        return conversation

    async def get_messages_for_participant(
        received_conn, username, account_username="", conversation=None
    ):
        assert received_conn is conn
        assert username == "sample_user"
        assert conversation is conversation_record
        calls["messages"] += 1
        return messages

    conversation_record = conversation

    monkeypatch.setattr(wingman.messages, "get_pool", get_pool)
    monkeypatch.setattr(
        wingman.messages.session_repo, "get_session_by_token", get_session_by_token
    )
    monkeypatch.setattr(
        wingman.messages.message_repo,
        "get_conversation_by_participant",
        get_conversation_by_participant,
    )
    monkeypatch.setattr(
        wingman.messages.message_repo,
        "get_messages_for_participant",
        get_messages_for_participant,
    )
    monkeypatch.setattr(
        wingman.messages, "format_db_messages", lambda rows, username: rows
    )

    result = asyncio.run(wingman.messages.wingman_messages("session-token"))

    assert result["conversation_id"] == "conversation-1"
    assert result["participant_name"] == "Sample User"
    assert result["messages"] == messages
    assert pool.acquire_count == 1
    assert calls == {"session": 1, "conversation": 1, "messages": 1}
