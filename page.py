import hashlib, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
from render import CARD, DEFAULT, check, render

URL = 'https://dragoncherry.github.io/app-builds/'
REMOTE = 'git@github.com:DragonCherry/app-builds.git'


def run(*args, timeout=90):
    return subprocess.check_output(args, timeout=timeout, stdin=subprocess.DEVNULL, text=True).strip()


def git(*args):
    return run('git', *args)


def verify(root, sha):
    for attempt in range(28):
        try:
            for name in ('', 'page.json'):
                data = subprocess.check_output(['curl','-fsS','--max-time','10',URL+name+'?v='+sha+'&n='+str(attempt)],timeout=12)
                if data != (root/(name or 'index.html')).read_bytes():
                    break
            else:
                return True
        except (subprocess.SubprocessError, OSError):
            pass
        if attempt == 0 and not (root/'page.json').exists():
            break
        time.sleep(4)
    return False


def perform(root, req):
    check(type(req) is dict, 'Expected an object')
    action = req.get('action')
    check(action in ('status','preview','publish','verify'), 'Unknown action')
    editing = action in ('preview','publish')
    check(set(req) == ({'action','base','changes'} if editing else {'action'}), 'Wrong fields')
    os.chdir(root)
    git('init','-q','-b','editor')
    git('fetch','-q','--depth=1',REMOTE,'refs/heads/main')
    git('checkout','-q','--detach','FETCH_HEAD')
    sha = git('rev-parse','HEAD')
    check(not git('ls-files','-s').startswith('120000') and not any(p.is_symlink() for p in root.rglob('*')), 'Symlink rejected')
    cfg = root/'page.json'
    old = json.loads(cfg.read_text()) if cfg.exists() else {}
    page = (root/'index.html').read_text()
    cards = [m[1] for m in CARD.finditer(page)]
    result = dict(sha=sha,url=URL,settings={**DEFAULT,**old},cards=cards)
    if editing:
        check(req['base'] == sha, 'Stale base. Read status again.')
        changes = req['changes']
        check(type(changes) is dict and changes.keys() <= DEFAULT.keys(), 'Invalid changes')
        config = {**old, **changes}
        # Generate from the current build metadata. Do not refresh badges or icons.
        run('/bin/zsh','-efc',"""
source "$KIT/scripts/lib/adhoc-pages.sh"
adhoc_refresh_status() { :; }
ADHOC_SKIP_DISPLAY=1
adhoc_write_root "$PWD"
""")
        index = root/'index.html'
        raw = index.read_text()
        output = render(raw, config, editing=True)
        links = lambda s: sorted(re.findall(r'<a class="btn" [^>]*href="([^"]+)"',s))
        check(links(page) and links(page)==links(output) and sorted(cards)==sorted(m[1] for m in CARD.finditer(output)), 'Install links or app list changed')
        index.write_text(output)
        cfg.write_text(json.dumps(config,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
        check(not git('status','--porcelain','--','apps','status.json','README.md','.nojekyll'), 'Build files changed')
        git('add','--','index.html','page.json')
        git('diff','--cached','--check')
        result.update(settings={**DEFAULT,**config},cards=[m[1] for m in CARD.finditer(output)],
                      changed=git('diff','--cached','--name-only').splitlines(),
                      digest=hashlib.sha256(index.read_bytes()).hexdigest())
        if action == 'preview':
            return result
        if result['changed']:
            git('commit','-q','-m','Update install page presentation')
            sha = git('rev-parse','HEAD')
            git('push','-q',REMOTE,'HEAD:refs/heads/main')
            result.update(sha=sha,pushed=True)
    if action in ('publish','verify'):
        result['verified'] = verify(root,sha)
    return result


if __name__ == '__main__':
    try:
        with tempfile.TemporaryDirectory(prefix='adhoc-editor-') as tmp:
            print(json.dumps(perform(Path(tmp), json.load(sys.stdin)),ensure_ascii=False))
    except ValueError as exc:
        print(json.dumps(dict(error=str(exc))))
    except subprocess.SubprocessError:
        print(json.dumps(dict(error='Git or generator failed. Check status before retrying.')))
