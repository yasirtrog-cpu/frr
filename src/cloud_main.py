import asyncio
from apify import Actor
from src.core import run_searches


async def main():
    async with Actor:
        actor_input = await Actor.get_input() or {}

        queries = actor_input.get("searchQueries") or []
        if isinstance(queries, str):
            queries = [q.strip() for q in queries.splitlines() if q.strip()]
        if not queries:
            raise ValueError("Provide product names in searchQueries.")

        limit = max(1, min(int(actor_input.get("maxResultsPerQuery", 10)), 30))
        workers = max(1, min(int(actor_input.get("maxConcurrency", 5)), 10))

        # Automatic Apify Proxy: no proxy field is requested from the customer.
        proxy_config = await Actor.create_proxy_configuration()
        if proxy_config is None:
            raise RuntimeError(
                "Apify Proxy is unavailable for this run. Check Proxy access "
                "and billing on the Apify account that started this Actor."
            )

        proxy_url = await proxy_config.new_url()
        Actor.log.info("Apify Proxy configured; requests will use it.")

        loop = asyncio.get_running_loop()
        rows = await loop.run_in_executor(
            None,
            lambda: run_searches(
                queries,
                limit,
                workers,
                lambda message: Actor.log.info(str(message)),
                proxy_url,
            ),
        )

        for row in rows:
            await Actor.push_data(row)

        Actor.log.info(f"Saved {len(rows)} records to the default Dataset.")


if __name__ == "__main__":
    asyncio.run(main())
