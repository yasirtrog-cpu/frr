import asyncio
from apify import Actor
from src.core import run_searches

async def main():
    async with Actor:
        data=await Actor.get_input() or {}
        queries=data.get("searchQueries") or []
        if isinstance(queries,str): queries=[q.strip() for q in queries.splitlines() if q.strip()]
        if not queries: raise ValueError("Provide product names in searchQueries.")
        limit=max(1,min(int(data.get("maxResultsPerQuery",10)),30))
        workers=max(1,min(int(data.get("maxConcurrency",5)),10))
        loop=asyncio.get_running_loop()
        rows=await loop.run_in_executor(None,lambda:run_searches(
            queries,limit,workers,lambda m:Actor.log.info(str(m))))
        for row in rows: await Actor.push_data(row)
        Actor.log.info(f"Saved {len(rows)} records to the default Dataset.")
        if __name__ == "__main__":
    asyncio.run(main())
