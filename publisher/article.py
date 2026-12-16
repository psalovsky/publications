"""Read and validate an article folder: articles/<slug>/article.md (+ images)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTICLES = ROOT / "articles"
NETWORKS = ("x", "instagram", "linkedin")
SECTION = re.compile(r"^## Post: (X|Instagram|LinkedIn)\s*$", re.M)
SLUG = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")
URL = re.compile(r"https?://\S+")


class Article:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.slug = self.folder.name
        raw = (self.folder / "article.md").read_text(encoding="utf-8")
        if not raw.startswith("---\n"):
            raise ValueError(f"{self.slug}: front matter is missing")
        head, body = raw[4:].split("\n---\n", 1)
        self.meta = parse_front_matter(head)
        parts = SECTION.split(body)
        self.body = parts[0].strip()
        self.posts = {}
        for name, text in zip(parts[1::2], parts[2::2]):
            text = re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()
            if text:
                self.posts[name.lower()] = text

    @property
    def status(self):
        return self.meta.get("status", "draft")

    @property
    def channels(self):
        return [c for c in self.meta.get("channels", []) if c in ("site",) + NETWORKS]

    def image_path(self):
        name = self.meta.get("image")
        return self.folder / name if name else None

    def post_text(self, network, url):
        return self.posts[network].replace("{url}", url)

    def public_url(self):
        from vibe_site import article_url  # the URL the posts will really carry
        return article_url(self.slug)

    def validate(self):
        errors = []
        if not SLUG.match(self.slug):
            errors.append("folder name must be YYYY-MM-DD-lowercase-slug")
        for key in ("title", "date", "summary"):
            if not self.meta.get(key):
                errors.append(f"front matter needs '{key}'")
        if self.meta.get("date") and not self.slug.startswith(self.meta["date"]):
            errors.append("date must match the folder name")
        if self.status not in ("draft", "approved"):
            errors.append("status must be draft or approved")
        if not self.body.lstrip().startswith("# "):
            errors.append("article body must start with '# Title'")
        image = self.image_path()
        if image is not None and (not image.is_file() or image.suffix.lower() not in (".jpg", ".jpeg", ".png")):
            errors.append("image must be a .jpg/.jpeg/.png file next to article.md")
        for net in NETWORKS:
            if net not in self.channels:
                continue
            if net not in self.posts:
                errors.append(f"channel '{net}' needs a '## Post: ...' section")
                continue
            text = self.post_text(net, self.public_url())
            if net == "x" and x_weight(text) > 280:
                errors.append(f"X post is {x_weight(text)} of 280 characters")
            if net == "instagram":
                if image is None:
                    errors.append("Instagram needs an image")
                if URL.search(self.posts[net]) or "{url}" in self.posts[net]:
                    errors.append("Instagram text must not contain links (use 'link in bio')")
                if len(text) > 2200:
                    errors.append("Instagram text is over 2,200 characters")
            if net == "linkedin" and len(text) > 3000:
                errors.append("LinkedIn text is over 3,000 characters")
        return errors


def x_weight(text):
    # X counts every link as 23; count non-ASCII as 2 to stay on the safe side.
    return sum(1 if ord(c) < 128 else 2 for c in URL.sub("x" * 23, text))


def parse_front_matter(text):
    meta = {}
    for line in text.splitlines():
        line = line.split(" #", 1)[0].rstrip()
        if not line.strip():
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            value = [v.strip().strip("'\"") for v in value[1:-1].split(",") if v.strip()]
        else:
            value = value.strip("'\"")
        meta[key.strip()] = value
    return meta


def all_articles():
    return [Article(p.parent) for p in sorted(ARTICLES.glob("*/article.md")) if not p.parent.name.startswith("_")]
