# Infraestrutura local

Banco Postgres local para desenvolvimento do backend (Prisma).

## Subir

Se existir um container avulso com o mesmo nome, remova-o primeiro:

```bash
docker rm -f specs-postgres
```

Depois suba o Postgres:

```bash
docker compose up -d
```

## Credenciais

- Usuário: `specs`
- Senha: `specs`
- Banco: `specs`
- Porta host: `5433`

## Verificar

```bash
docker compose ps
```

```bash
docker compose exec postgres pg_isready -U specs
```

## Parar

```bash
docker compose down
```