# ADR 0001 — Modüler monolit ve arka plan işçileri

**Durum** Önerildi.

FastAPI, Pydantic v2, SQLAlchemy 2, Alembic ve psycopg 3 kullanılır. FastAPI OpenAPI üretir. Pydantic giriş ve domain sınırını, SQLAlchemy repository işlemini, Alembic migration'ı üstlenir. REST v1 ve asenkron iş durumu kaynak sözleşmesidir. Ayrı süreç aynı Python domain paketini çağırır. DB iş tablosu retry ve lease sağlar.

İşçiyi web sürecine almak kısa pilotta yalın görünür ancak yeniden başlatma ve CPU işi API yanıtını etkiler. Mikroservisler ilk pilotta dağıtık transaction, izleme ve dağıtım yükü ekler. Redis ancak ölçülmüş kuyruk/önbellek gereksinimiyle değerlendirilir. Polling ilk seçimdir. SSE tek yönlü güncellemeler için sonraki aday. WebSocket yalnız çift yönlü düşük gecikmeli gereksinim kanıtlanırsa.

Phase 1 kapısı health, OpenAPI üretimi, schema round trip, migration ileri/geri ve iş lease/retry testi. Framework ve sürümler birlikte kilitlenir. [FastAPI](https://github.com/fastapi/fastapi) · [Pydantic](https://docs.pydantic.dev/latest/) · [SQLAlchemy](https://docs.sqlalchemy.org/en/20/) · [Alembic](https://alembic.sqlalchemy.org/) · [Mimari](../SYSTEM_ARCHITECTURE.md)
