import subprocess
import sys
from html import escape

def build_tree(out):
    #out = subprocess.run(["./7-zip/7z", "l", "-slt", "-ba", "aa.zip"],capture_output=True, text=True, encoding="utf-8", errors="replace",).stdout
    items = []
    for block in out.split("\n\n"):
        d = {}
        for line in block.splitlines():
            if " = " in line:
                k, v = line.split(" = ", 1)
                d[k.strip()] = v
        if "Path" in d:
            is_dir = d.get("Folder") == "+" or d.get("Attributes", "").startswith("D")
            items.append((d["Path"].replace("\\", "/"), is_dir, d.get("Size", "")))  
    root = {}
    for item in items:
        node = root
        for part in filter(None, item[0].split("/")):
            node = node.setdefault(part, {'attr':(item[0],item[2])})
    return root

def render(node):
    if not node:
        return ""
    out = ["<ul>"]
    for name, children in node.items():
        if isinstance(children, dict) and len(children) > 1 :
            out.append(
                f'<li><details><summary>{escape(name)}</summary>{render(children)}</details></li>'
            )
        else:
            if name != 'attr':
                ext = name.split(".")[-1]
                path = children['attr'][0]
                size = children['attr'][1]
                out.append(                
                    f'''<li class='leaf' data-ext="{ext}"><a href='{{prepath}}/download/{path}'>{escape(name)} >> {int(size)/1024:.2f}KB</a></li>'''
                )
    out.append("</ul>")
    return "".join(out)

def ztree(txt):
    return render(build_tree(txt))


