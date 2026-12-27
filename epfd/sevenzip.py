import subprocess
import sys
from html import escape
# quote() makes file names safe inside the href links.
from urllib.parse import quote

def build_tree(out):
    #out = subprocess.run(["./7-zip/7z", "l", "-slt", "-ba", "--"و "aa.zip"],capture_output=True, text=True, encoding="utf-8", errors="replace",).stdout
    items = []
    for block in out.split("\n\n"):
        d = {}
        for line in block.splitlines():
            if " = " in line:
                k, v = line.split(" = ", 1)
                d[k.strip()] = v
        if "Path" in d:
            enc = d.get("Encrypted") == "+"
            isdir = d.get("Folder") == "+"
            items.append((d["Path"].replace("\\", "/"), enc, d.get("Size", ""), isdir))  
    root = {}
    for item in items:
        node = root
        for part in filter(None, item[0].split("/")):
            node = node.setdefault(part, {'attr':(item[0],item[1],item[2],item[3])})
    return root

def render(node):
    if not node:
        return ""
    out = []
    for name, children in node.items():
        if isinstance(children, dict) and children['attr'][3]:
            out.append(f'<details><summary>{escape(name)}</summary>{render(children)}</details>')
        else:
            if name != 'attr':
                # escape() / quote(): a file name inside the archive can contain quotes or < > and must never break out of the HTML (XSS).
                ext = escape(name.split(".")[-1])
                path = quote(children['attr'][0])
                enc = children['attr'][1]
                # A missing or empty size would crash int() (500 error), so fall back to 0.
                try:
                    size = int(children['attr'][2])
                except ValueError:
                    size = 0
                if enc:
                    out.append(f'''<div class='leaf' data-ext="{ext}"><a href='{{prepath}}/download/enc/{path}'>{escape(name)} >> {size/1024:.2f}KB</a></div>''')
                else:
                    out.append(f'''<div class='leaf' data-ext="{ext}"><a href='{{prepath}}/download/{path}'>{escape(name)} >> {size/1024:.2f}KB</a></div>''')
    return "".join(out)

def ztree(txt):
    return render(build_tree(txt))

