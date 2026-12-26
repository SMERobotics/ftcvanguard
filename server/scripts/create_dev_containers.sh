sudo docker run -d --name vanguard-redis -p 6379:6379 redis:latest
sudo docker run -d \
  --name vanguard-postgres \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_DB=vanguard \
  -p 5432:5432 \
  -v pgdata:/var/lib/postgresql \
  postgres:latest