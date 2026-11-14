"""REAL cloud test. Explicit disposable project + two pre-created Auth users required."""
import asyncio
import os
import secrets
import pytest
import httpx
from backend.supabase_repository import Config,AuthService,SupabaseRepository,CloudError


@pytest.mark.skipif(os.getenv('RUN_SUPABASE_INTEGRATION')!='1',reason='BLOCKED: authorized disposable Supabase project and two user JWTs not supplied')
def test_real_supabase_owner_isolation_and_private_storage():
    async def scenario():
        config=Config.environment()
        async with httpx.AsyncClient(timeout=20) as client:
            auth=AuthService(config,client)
            a=await auth.verify(os.environ['SUPABASE_TEST_TOKEN_A'])
            b=await auth.verify(os.environ['SUPABASE_TEST_TOKEN_B'])
            assert a.user_id!=b.user_id
            owner=SupabaseRepository(config,client,a);other=SupabaseRepository(config,client,b)
            session=await owner.start_session('web','Explicit integration test')
            # Real synthetic JPEG, unique per run. No people or personal imagery.
            import cv2,numpy as np
            jpeg=cv2.imencode('.jpg',np.random.default_rng().integers(0,255,(64,64,3),np.uint8))[1].tobytes()
            label='integration-'+secrets.token_hex(5)
            key=None
            try:
                result=await owner.save(jpeg,label,[{'label':label,'confidence':.9,'box':[0,0,10,10],'distance_m':None}],100,session)
                key=result['id'];assert result['saved']
                assert await owner.image(key)==jpeg
                assert any(row['id']==key for row in await owner.search(label))
                assert not await other.search(label)
                with pytest.raises(CloudError):await other.image(key)
                with pytest.raises(CloudError):await other.delete(key)
                await owner.question('What sign?',label,'en',[key],'integration-test')
                assert any(row['answer']==label for row in await owner.history())
            finally:
                if key:await owner.delete(key)  # Durable deletion; two-minute grace applies.
    asyncio.run(scenario())
