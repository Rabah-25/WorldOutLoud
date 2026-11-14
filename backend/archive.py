"""Explicit one-way Supabase archive, not an automatic replication/deletion service."""
import asyncio
import os
from uuid import UUID
import httpx
from dotenv import load_dotenv
from .store import Store


async def archive():
    load_dotenv()
    url = os.environ['SUPABASE_URL'].rstrip('/')
    if not url.startswith('https://'):
        raise ValueError('Supabase requires HTTPS')
    key = os.environ['SUPABASE_SERVICE_ROLE_KEY']
    store = Store(os.getenv('DATA_DIR', 'data'))
    headers = {'apikey': key, 'Authorization': 'Bearer ' + key}
    async with httpx.AsyncClient(headers=headers, timeout=30) as client:
        for row in store.search(limit=500):
            image = (store.root / (str(UUID(row['id'])) + '.jpg')).read_bytes()
            path = row['id'] + '.jpg'
            response = await client.post(url+'/storage/v1/object/'+os.getenv('SUPABASE_BUCKET','observations')+'/'+path,
                                         content=image, headers={'Content-Type':'image/jpeg','x-upsert':'true'})
            response.raise_for_status()
            response = await client.post(url+'/rest/v1/observations', json={**row,'image_path':path},
                                         headers={'Prefer':'resolution=merge-duplicates'})
            response.raise_for_status()
            print('Archived', row['id'])


if __name__ == '__main__':
    asyncio.run(archive())
