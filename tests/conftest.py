import os

# Los tests nunca usan la base ni Redis de desarrollo: se fijan antes de importar `app`,
# porque la configuración se cachea en el primer uso.
URL_BASE_DATOS_TEST = "postgresql+psycopg://entorno:entorno@localhost:5432/entorno_test"
URL_REDIS_TEST = "redis://localhost:6379/15"

os.environ["DATABASE_URL"] = URL_BASE_DATOS_TEST
os.environ["REDIS_URL"] = URL_REDIS_TEST
