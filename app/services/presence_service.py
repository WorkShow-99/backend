
import uuid






from app.core.redis import redis_client
from app.websocket.manager import manager

CONNECTION_TTL = 60


def user_connections_key(user_id: int) -> str:
    return f"presence:user:{user_id}"


def admin_connections_key() -> str:
    return "presence:admin"


def connection_expiry_key(connection_id: str) -> str:
    return f"presence:connection:{connection_id}"


# async def _register_connection(
#     connections_key: str,
#     owner: str,
# ) -> str:
#     connection_id = str(uuid.uuid4())

#     async with redis_client.pipeline(transaction=True) as pipe:
#         pipe.sadd(connections_key, connection_id)
#         pipe.set(
#             connection_expiry_key(connection_id),
#             owner,
#             ex=CONNECTION_TTL,
#         )
#         await pipe.execute()

#     return connection_id



async def _register_connection(
    connections_key: str,
    owner: str,
) -> tuple[str, bool]:
    connection_id = str(uuid.uuid4())

    script = """
        local connections = redis.call('SMEMBERS', KEYS[1])

        for _, connection_id in ipairs(connections) do
            local expiry_key = ARGV[4] .. connection_id

            if redis.call('EXISTS', expiry_key) == 0 then
                redis.call('SREM', KEYS[1], connection_id)
            end
        end

        local previous_count = redis.call('SCARD', KEYS[1])

        redis.call('SADD', KEYS[1], ARGV[1])
        redis.call('SET', KEYS[2], ARGV[2], 'EX', ARGV[3])

        if previous_count == 0 then
            return 1
        end

        return 0
        """

    # became_online = await redis_client.eval(
    #     script,
    #     2,
    #     connections_key,
    #     connection_expiry_key(connection_id),
    #     connection_id,
    #     owner,
    #     CONNECTION_TTL,
    # )
    became_online = await redis_client.eval(
        script,
        2,
        connections_key,
        connection_expiry_key(connection_id),
        connection_id,
        owner,
        CONNECTION_TTL,
        "presence:connection:",
)

    return connection_id, bool(became_online)




# async def register_user_connection(
#     user_id: int,
# ) -> tuple[str, bool]:
#     return await _register_connection(
#         user_connections_key(user_id),
#         f"user:{user_id}",
#     )



# async def register_admin_connection() -> str:
#     return await _register_connection(
#         admin_connections_key(),
#         "admin",
#     )


async def register_user_connection(
    user_id: int,
) -> tuple[str, bool]:
    return await _register_connection(
        user_connections_key(user_id),
        f"user:{user_id}",
    )


async def register_admin_connection() -> tuple[str, bool]:
    return await _register_connection(
        admin_connections_key(),
        "admin",
    )

async def refresh_user_connection(
    user_id: int,
    connection_id: str,
) -> bool:
    return await _refresh_connection(
        user_connections_key(user_id),
        connection_id,
        f"user:{user_id}",
    )


async def refresh_admin_connection(connection_id: str) -> bool:
    return await _refresh_connection(
        admin_connections_key(),
        connection_id,
        "admin",
    )


# async def _refresh_connection(
#     connections_key: str,
#     connection_id: str,
#     expected_owner: str,
# ) -> bool:
#     expiry_key = connection_expiry_key(connection_id)

#     stored_owner = await redis_client.get(expiry_key)

#     if stored_owner != expected_owner:
#         await redis_client.srem(connections_key, connection_id)
#         return False

#     await redis_client.expire(expiry_key, CONNECTION_TTL)
#     return True



async def _refresh_connection(
    connections_key: str,
    connection_id: str,
    expected_owner: str,
) -> bool:
    script = """
    local owner = redis.call('GET', KEYS[2])

    if owner ~= ARGV[1] then
        redis.call('SREM', KEYS[1], ARGV[2])
        return 0
    end

    redis.call('EXPIRE', KEYS[2], ARGV[3])
    return 1
    """

    result = await redis_client.eval(
        script,
        2,
        connections_key,
        connection_expiry_key(connection_id),
        expected_owner,
        connection_id,
        CONNECTION_TTL,
    )

    return bool(result)


# async def _unregister_connection(
#     connections_key: str,
#     connection_id: str,
# ) -> None:
#     script = """
#     redis.call('SREM', KEYS[1], ARGV[1])
#     redis.call('DEL', KEYS[2])
#     return 1
#     """

#     await redis_client.eval(
#         script,
#         2,
#         connections_key,
#         connection_expiry_key(connection_id),
#         connection_id,
#     )



async def _unregister_connection(
    connections_key: str,
    connection_id: str,
) -> bool:
    script = """
    local removed = redis.call('SREM', KEYS[1], ARGV[1])

    redis.call('DEL', KEYS[2])

    if removed == 1 and redis.call('SCARD', KEYS[1]) == 0 then
        return 1
    end

    return 0
    """

    became_offline = await redis_client.eval(
        script,
        2,
        connections_key,
        connection_expiry_key(connection_id),
        connection_id,
    )

    return bool(became_offline)


async def _cleanup_stale_connections(connections_key: str) -> int:
    script = """
    local connections = redis.call('SMEMBERS', KEYS[1])
    local removed = 0

    for _, connection_id in ipairs(connections) do
        local expiry_key = ARGV[1] .. connection_id

        if redis.call('EXISTS', expiry_key) == 0 then
            redis.call('SREM', KEYS[1], connection_id)
            removed = removed + 1
        end
    end

    return removed
    """

    result = await redis_client.eval(
        script,
        1,
        connections_key,
        "presence:connection:",
    )

    return int(result)



async def _cleanup_stale_connections_with_status(
    connections_key: str,
) -> tuple[int, bool]:
    script = """
    local connections = redis.call('SMEMBERS', KEYS[1])
    local removed = 0

    for _, connection_id in ipairs(connections) do
        local expiry_key = ARGV[1] .. connection_id

        if redis.call('EXISTS', expiry_key) == 0 then
            redis.call('SREM', KEYS[1], connection_id)
            removed = removed + 1
        end
    end

    local remaining = redis.call('SCARD', KEYS[1])
    local became_offline = 0

    if removed > 0 and remaining == 0 then
        became_offline = 1
    end

    return {removed, became_offline}
    """

    result = await redis_client.eval(
        script,
        1,
        connections_key,
        "presence:connection:",
    )

    return int(result[0]), bool(result[1])



# async def unregister_user_connection(
#     user_id: int,
#     connection_id: str,
# ) -> None:
#     await _unregister_connection(
#         user_connections_key(user_id),
#         connection_id,
#     )


# async def unregister_admin_connection(connection_id: str) -> None:
#     await _unregister_connection(
#         admin_connections_key(),
#         connection_id,
#     )



async def unregister_user_connection(
    user_id: int,
    connection_id: str,
) -> bool:
    return await _unregister_connection(
        user_connections_key(user_id),
        connection_id,
    )


async def unregister_admin_connection(
    connection_id: str,
) -> bool:
    return await _unregister_connection(
        admin_connections_key(),
        connection_id,

    )
# async def _unregister_connection(
#     connections_key: str,
#     connection_id: str,
# ) -> None:
#     async with redis_client.pipeline(transaction=True) as pipe:
#         pipe.srem(connections_key, connection_id)
#         pipe.delete(connection_expiry_key(connection_id))
#         await pipe.execute()


# async def _cleanup_stale_connections(connections_key: str) -> int:
#     connection_ids = await redis_client.smembers(connections_key)
#     stale_connections = []

#     for connection_id in connection_ids:
#         exists = await redis_client.exists(
#             connection_expiry_key(connection_id)
#         )

#         if not exists:
#             stale_connections.append(connection_id)

#     if stale_connections:
#         await redis_client.srem(connections_key, *stale_connections)

#     return len(stale_connections)


async def cleanup_stale_user_connections(user_id: int) -> int:
    return await _cleanup_stale_connections(
        user_connections_key(user_id)
    )


async def cleanup_stale_admin_connections() -> int:
    return await _cleanup_stale_connections(admin_connections_key())


async def is_user_online(user_id: int) -> bool:
    await cleanup_stale_user_connections(user_id)

    return bool(
        await redis_client.scard(user_connections_key(user_id))
    )


async def are_admins_online() -> bool:
    await cleanup_stale_admin_connections()

    return bool(
        await redis_client.scard(admin_connections_key())
    )



async def get_online_user_ids() -> list[int]:
    online_user_ids = []

    async for key in redis_client.scan_iter(
        match="presence:user:*",
        count=100,
    ):
        try:
            user_id = int(key.split(":")[-1])
        except ValueError:
            continue

        await _cleanup_stale_connections(key)

        connection_count = await redis_client.scard(key)

        if connection_count > 0:
            online_user_ids.append(user_id)

    return sorted(online_user_ids)