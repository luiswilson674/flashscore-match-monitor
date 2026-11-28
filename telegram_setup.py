"""Verify the approved bot and deliver a test only to a code-matched private chat."""
import base64
import hashlib
import json
import os
import urllib.request
from cryptography.fernet import Fernet

def main():
    token=os.environ['TELEGRAM_BOT_TOKEN']
    def call(method, data=None):
        req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,
            data=json.dumps(data or {}).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=20) as r: answer=json.load(r)
        if not answer.get('ok'): raise RuntimeError('Telegram response failed')
        return answer['result']
    me=call('getMe')
    if me.get('username','').lower()!='bebooonlinebot':
        raise RuntimeError('Unexpected bot')
    print('BOT_VERIFIED @bebooonlinebot',flush=True)
    code='fs-'+hashlib.sha256((token+'|pairing-v1').encode()).hexdigest()[:12]
    updates=call('getUpdates',{'allowed_updates':['message'],'limit':100})
    candidates=set()
    for update in updates:
        msg=update.get('message',{})
        if msg.get('chat',{}).get('type')=='private' and msg.get('text','').strip() in (code,'/start '+code):
            candidates.add(msg['chat']['id'])
    if not candidates:
        print('PAIRING_REQUIRED: send the pairing code to the bot, then rerun this workflow.',flush=True)
        return
    if len(candidates)!=1: raise RuntimeError('Ambiguous pairing')
    chat=candidates.pop()
    call('sendMessage',{'chat_id':chat,'text':'⚽ Тест доставки: бот для мониторинга футбола подключён. Проверка матчей ещё настраивается.'})
    cipher=Fernet(base64.urlsafe_b64encode(hashlib.sha256(token.encode()).digest()))
    print('ENCRYPTED_CHAT_ID='+cipher.encrypt(str(chat).encode()).decode(),flush=True)
    print('TELEGRAM_TEST_DELIVERED',flush=True)

if __name__=='__main__':
    try: main()
    except Exception as e:
        # Exception messages can contain a token-bearing Telegram URL: never print them.
        print('Telegram setup failed:',type(e).__name__,flush=True)
        raise SystemExit(1)
