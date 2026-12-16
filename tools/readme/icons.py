"""Tech-stack rows (which tools appear in which SVG) and the devicon loader."""
import os
import re

ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")

ROWS = {
    "stack-ai.svg": ("AI and machine learning", [
        ("tensorflow-original", "TensorFlow"), ("pytorch-original", "PyTorch"), ("scikitlearn-original", "scikit-learn"),
        ("pandas-original", "pandas"), ("seaborn-original", "seaborn"), ("opencv-original", "OpenCV")]),
    "stack-backend.svg": ("Backend and databases", [
        ("nodejs-original", "Node.js"), ("express-original", "Express"), ("nestjs-original", "NestJS"),
        ("django-plain", "Django"), ("flask-original", "Flask"), ("postgresql-original", "PostgreSQL"),
        ("mysql-original", "MySQL"), ("mongodb-original", "MongoDB"), ("redis-original", "Redis"),
        ("microsoftsqlserver-plain", "SQL Server"), ("mariadb-original", "MariaDB")]),
    "stack-frontend.svg": ("Frontend and mobile", [
        ("react-original", "React"), ("nextjs-original", "Next.js"), ("vuejs-original", "Vue.js"),
        ("react-original", "React Native"), ("flutter-original", "Flutter"), ("tailwindcss-original", "Tailwind CSS"),
        ("bootstrap-original", "Bootstrap"), ("html5-original", "HTML5"), ("css3-original", "CSS3")]),
    "stack-cloud.svg": ("Cloud, DevOps and architecture", [
        ("amazonwebservices-original", "AWS"), ("googlecloud-original", "Google Cloud"), ("azure-original", "Azure"),
        ("docker-original", "Docker"), ("nginx-original", "NGINX"), ("git-original", "Git"), ("linux-plain", "Linux"),
        ("bash-original", "Bash"), ("grafana-original", "Grafana"), ("firebase-plain", "Firebase")]),
    "stack-languages.svg": ("Languages and core tools", [
        ("python-original", "Python"), ("typescript-original", "TypeScript"), ("javascript-original", "JavaScript"),
        ("c-original", "C"), ("cplusplus-original", "C++"), ("csharp-original", "C#"), ("dotnetcore-original", ".NET"),
        ("jest-plain", "Jest"), ("postman-original", "Postman"), ("figma-original", "Figma")]),
}

FILL_FIX = {"c-original": ("#a9bacd", "#3949AB")}   # the newer C logo is too pale on a light tile


def load_icon(name, uid):
    raw = open(os.path.join(ICONS, name + ".svg"), encoding="utf-8").read()
    raw = re.sub(r"<\?xml.*?\?>|<!--.*?-->|<!DOCTYPE.*?>|<metadata.*?</metadata>", "", raw, flags=re.S)
    vb = re.search(r'viewBox="([^"]+)"', raw).group(1)
    inner = re.sub(r"^.*?<svg[^>]*>", "", raw, count=1, flags=re.S)
    inner = inner[:inner.rfind("</svg>")]
    ids = set(re.findall(r'\bid="([^"]+)"', inner))
    for i in sorted(ids, key=len, reverse=True):
        p = f"{uid}-{i}"
        inner = inner.replace(f'id="{i}"', f'id="{p}"').replace(f"url(#{i})", f"url(#{p})")
        inner = inner.replace(f'href="#{i}"', f'href="#{p}"')
    if name in FILL_FIX:
        a, b = FILL_FIX[name]
        inner = inner.replace(a, b)
    inner = re.sub(r"\s+", " ", inner)
    return f'<symbol id="{uid}" viewBox="{vb}">{inner}</symbol>'
