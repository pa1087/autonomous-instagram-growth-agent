import os, time, requests

def publish(post):
    if os.getenv('PUBLISHING_ENABLED','false').lower()!='true': raise RuntimeError('Live publishing is disabled. Configure credentials and set PUBLISHING_ENABLED=true.')
    uid=os.getenv('IG_USER_ID'); token=os.getenv('IG_ACCESS_TOKEN')
    if not uid or not token: raise RuntimeError('IG_USER_ID and IG_ACCESS_TOKEN are required.')
    version=os.getenv('INSTAGRAM_API_VERSION','v27.0'); base=f'https://graph.facebook.com/{version}/{uid}'; session=requests.Session()
    payload={'caption':post['caption'],'access_token':token}
    if post['format']=='REEL': payload.update({'media_type':'REELS','video_url':post['media_url'],'share_to_feed':'true'})
    else: payload['image_url']=post['media_url']
    created=session.post(f'{base}/media',data=payload,timeout=60); created.raise_for_status(); container=created.json().get('id')
    if not container: raise RuntimeError('Instagram did not return a media container ID.')
    for _ in range(24):
        status=session.get(f'https://graph.facebook.com/{version}/{container}',params={'fields':'status_code','access_token':token},timeout=30); status.raise_for_status(); code=status.json().get('status_code')
        if code in {'FINISHED','PUBLISHED'}: break
        if code in {'ERROR','EXPIRED'}: raise RuntimeError(f'Instagram media processing failed: {code}')
        time.sleep(5)
    else: raise TimeoutError('Instagram media container did not finish processing.')
    result=session.post(f'{base}/media_publish',data={'creation_id':container,'access_token':token},timeout=60); result.raise_for_status(); media_id=result.json().get('id')
    if not media_id: raise RuntimeError('Instagram publish response did not include a media ID.')
    return media_id
