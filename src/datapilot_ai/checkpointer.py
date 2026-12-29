
import os
import asyncio

from contextlib import asynccontextmanager

import psycopg

from dotenv import load_dotenv
from psycopg.conninfo import make_conninfo
from langgraph.checkpoint.postgres import PostgresSaver


load_dotenv()


DB_URI = make_conninfo(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT", "5432"),
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USERNAME"),
    password=os.getenv("DB_PASSWORD"),
)


class AsyncPostgresAdapter(PostgresSaver):

    async def aget_tuple(self, config):

        return await asyncio.to_thread(
            self.get_tuple,
            config
        )

    async def aput(
        self,
        config,
        checkpoint,
        metadata,
        new_versions
    ):

        return await asyncio.to_thread(
            self.put,
            config,
            checkpoint,
            metadata,
            new_versions
        )

    async def aput_writes(
        self,
        config,
        writes,
        task_id,
        task_path=""
    ):

        await asyncio.to_thread(
            self.put_writes,
            config,
            writes,
            task_id,
            task_path
        )

    async def alist(
        self,
        config,
        *,
        filter=None,
        before=None,
        limit=None
    ):

        checkpoints = await asyncio.to_thread(
            lambda: list(
                self.list(
                    config,
                    filter=filter,
                    before=before,
                    limit=limit
                )
            )
        )

        for checkpoint in checkpoints:
            yield checkpoint

    async def adelete_thread(self, thread_id):

        await asyncio.to_thread(
            self.delete_thread,
            thread_id
        )


@asynccontextmanager
async def get_checkpointer():

    connection = await asyncio.to_thread(
        psycopg.connect,
        DB_URI,
        autocommit=True,
        prepare_threshold=0,
        row_factory=psycopg.rows.dict_row
    )

    try:

        checkpointer = AsyncPostgresAdapter(connection)

        await asyncio.to_thread(checkpointer.setup)

        yield checkpointer

    finally:

        await asyncio.to_thread(connection.close)
