"""Supabase durable retention worker. No local jobs, DB, images or deletion journal."""
import asyncio
import os
import httpx
from dotenv import load_dotenv
from .supabase_repository import Config, CloudError, checked


async def cleanup_batch(config, client, service_key):
    headers={'apikey':service_key,'Authorization':'Bearer '+service_key}
    async def rpc(name,payload):
        result=await checked(client,'POST',config.url+'/rest/v1/rpc/'+name,headers=headers,json=payload)
        return result.json() if result.content else None
    jobs=await rpc('cleanup_claim',{'p_limit':50})
    completed=0
    for job in jobs:
        try:
            # Repeating Storage DELETE after a crash is safe, including an empty prefix result.
            await checked(client,'DELETE',config.url+'/storage/v1/object/observations',headers=headers,
                          json={'prefixes':[job['image_path']]})
            await rpc('cleanup_complete',{'p_job':job['id'],'p_lease':job['lease_token']})
            completed+=1
        except CloudError as error:
            try:
                await rpc('cleanup_retry',{'p_job':job['id'],'p_lease':job['lease_token'],'p_error':error.code})
            except CloudError:
                pass  # The database lease expires, so a later worker can retry.
    return {'claimed':len(jobs),'completed':completed,'pending_retry':len(jobs)-completed}


async def main():
    load_dotenv()
    key=os.getenv('SUPABASE_SERVICE_ROLE_KEY')
    if not key:
        raise CloudError('SUPABASE_CLEANUP_NOT_CONFIGURED')
    async with httpx.AsyncClient(timeout=20) as client:
        print(await cleanup_batch(Config.environment(),client,key))


if __name__=='__main__':asyncio.run(main())
