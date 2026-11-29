import pytest
from backend.live import image_budget,image_budgets
from backend.supabase_repository import CloudError

def test_reconnect_and_language_switch_do_not_renew_the_test_image_allowance():
    image_budgets.clear();first=image_budget('owner','Acceptance-01',1,now=1);first['count']=1
    resumed=image_budget('owner','Acceptance-01',3,now=120)
    assert resumed is first and resumed['count']==1 and resumed['limit']==1
    assert image_budget('other','Acceptance-01',1,now=121)['count']==0

def test_image_budget_rejects_malformed_limits_and_scopes():
    for limit in (True,4,-1,'3'):
        with pytest.raises(CloudError):image_budget('owner','valid',limit,now=1)
    with pytest.raises(CloudError):image_budget('owner','private/url',1,now=1)
