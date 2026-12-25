"""Use the public Sol socket protocol with a temporary installation."""
import os, subprocess, tempfile, time, socket, json, http.client
from install_sol import Path,stage

with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    stage(folder)
    addr=tmp+'/thoth.sock'
    child=subprocess.Popen(['./thoth'],cwd=tmp,env=dict(os.environ,SOL_APP_LISTEN='unix://'+addr))
    try:
        for _ in range(100):
            if Path(addr).is_socket():break
            time.sleep(.03)
        def request(path,args=None,headers=None,status=200):
            c=http.client.HTTPConnection('localhost')
            c.sock=socket.socket(socket.AF_UNIX)
            c.sock.connect(addr)
            c.request('POST' if args is not None else 'GET',path,json.dumps(args) if args is not None else None,headers if headers is not None else {'Sol-Self':'1'})
            res=c.getresponse()
            data=res.read()
            assert res.status==status,(res.status,data[:200])
            c.close()
            return json.loads(data) if args is not None else data
        request('/',headers={},status=403)
        assert b'/_sol/theme.css' in request('/')
        assert b'/_sol/nav' in request('/navigation.js')
        assert request('/file/3300')[:2]==b'PK'
        base='/_sol/actions/thoth.'
        assert request(base+'search',{'query':'Plato'})['total']>0
        assert request(base+'search',{'query':'道德','full':True})['total']>0
        assert request(base+'edition',{'id':'33504'})['related_ids']
        assert request(base+'read',{'id':'3300','section':3})['text']
        assert request(base+'cite',{'id':'3300'})['type']=='book'
        assert request(base+'search',{}, {'Sol-Self':'1','Sol-Dry-Run':'1'})['description']
        request(base+'read',{'id':'3300','section':0},status=400)
        print('Sol socket contract passed')
    finally:
        child.terminate()
        child.wait()
