from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from config.settings import Settings


class SQLServerClientError(Exception):
    """Raised when establishing/closing a database connection or executing a query fails."""

class SQLServerClient:
    def __init__(self, logger):
        self.logger = logger
        self.engine = None

    def _get_connection_url(self) -> URL:
        """Build SQL Server 2025 connection URL for SQLAlchemy"""

        if not Settings.SQL_SERVER_USER or not Settings.SQL_SERVER_PASSWORD:
            raise EnvironmentError("Set INDICATORS_DB_USER and INDICATORS_DB_PASSWORD")

        return URL.create(
            "mssql+pyodbc",
            username=Settings.SQL_SERVER_USER,
            password=Settings.SQL_SERVER_PASSWORD,
            host=Settings.SQL_SERVER_HOST,
            database=Settings.SQL_SERVER_DB,
            query={
                "driver": Settings.SQL_SERVER_DRIVER,
                "TrustServerCertificate": Settings.SQL_SERVER_TRUST_CERTIFICATE,
                "Encrypt": Settings.SQL_SERVER_ENCRYPT,
            },
        )

    def connect(self) -> None:
        """Establish database connection"""

        try:
            url = self._get_connection_url()

            self.engine = create_engine(
                url,
                fast_executemany=Settings.SQL_SERVER_FAST_EXECUTEMANY,
                connect_args={"timeout": Settings.SQL_SERVER_LOGIN_TIMEOUT},
            )
            with self.engine.connect():
                pass
            self.logger.info(
                f"Connected to {Settings.SQL_SERVER_HOST}/{Settings.SQL_SERVER_DB}"
            )

        except Exception as e:
            # Release the engine if it was created but the connection failed
            if self.engine:
                self.engine.dispose()
                self.engine = None

            # raise:
            # 1) stops the program from continuing without a connection
            # 2) lets the caller decide what to do
            # 3) "from e" keeps the original error linked to the new one
            raise SQLServerClientError(f"Error while connecting to database: {e}") from e

    def execute_query(self, query: str) -> None:
        """Execute a SQL statement in its own transaction (commits on success)"""

        try:
            if not self.engine:
                raise RuntimeError("Not connected. Call connect() first")

            with self.engine.begin() as conn:
                conn.execute(text(query))

        except Exception as e:
            raise SQLServerClientError(f"Error while executing the query {query}: {e}") from e

    def execute_procedure(self, procedure_name: str) -> None:
        try:
            self.execute_query(f"EXEC {procedure_name}")
        except SQLServerClientError as e:
            raise SQLServerClientError(f"Failed to execute procedure '{procedure_name}': {e}") from e

    def disconnect(self) -> None:
        """Close database connection"""

        try:
            if self.engine:
                self.engine.dispose()
                self.logger.info("Disconnected from database")

        except Exception as e:
            raise SQLServerClientError(f"Error while disconnecting from database: {e}") from e

        finally:
            self.engine = None
