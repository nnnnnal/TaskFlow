
from redis_client import redis_client

# 1. 写入数据
redis_client.set("taskflow:test", "Hello Redis")

# 2. 读取数据
value = redis_client.get("taskflow:test")

print("读取结果：", value)

# 3. 设置过期时间（60秒）
redis_client.expire("taskflow:test", 60)

# 4. 查看剩余有效时间
ttl = redis_client.ttl("taskflow:test")

print("剩余有效时间：", ttl)

# 5. 删除数据
redis_client.delete("taskflow:test")

# 6. 再次读取
value = redis_client.get("taskflow:test")

print("删除后的结果：", value)
