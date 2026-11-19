
import redis

# 创建 Redis 客户端
redis_client = redis.Redis(
    host="127.0.0.1",
    port=6379,
    db=0,
    decode_responses=True,
    socket_connect_timeout=1,
    socket_timeout=1
)

