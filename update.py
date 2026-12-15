from __future__ import annotations

import os
import re
import json
import urllib.request

# ==================== 配置区 ====================
PILI_REPO = "bggRGjQaUbCoE/PiliPlus"
ZHIHU_SOURCE_URL = "https://github.com/huamurui/zhihu-minus-minus/releases/latest/download/altstore-source.json"
TIEBA_REPO = "infinityf4p/TiebaPure-iOS"
HENTAIPARK_REPO = "twobirdsfly/Hentai-Park"
CODA_REPO = "Wow-CaiCai/Coda"

SOURCE_NAME = "JiPengLin 的精选加速源"
SOURCE_IDENTIFIER = "com.jipenglin.custom.source"

# 国内镜像下载代理前缀
IPA_PROXY_PREFIX = "https://gh-proxy.com/"

# 1. PiliPlus 配置
PILI_BUNDLE_ID = "com.example.piliplus"
PILI_CDN = "https://cdn.jsdelivr.net/gh/bggRGjQaUbCoE/PiliPlus@main"
PILI_ICON = f"{PILI_CDN}/assets/images/logo/logo.png"
PILI_SCREENSHOTS = [
    f"{PILI_CDN}/assets/screenshots/510shots_so.png",
    f"{PILI_CDN}/assets/screenshots/174shots_so.png",
    f"{PILI_CDN}/assets/screenshots/850shots_so.png"
]

# 2. TiebaPure 贴吧配置（使用提取自官方 IPA 的原生高清图标）
TIEBA_BUNDLE_ID = "com.infinityf4p.TiebaPure"
TIEBA_ICON = "https://cdn.jsdelivr.net/gh/bebound/AltGallery@master/apps/TiebaPure/icon.png"

# 3. HentaiPark 配置
HENTAIPARK_BUNDLE_ID = "com.hentaipark.hentaiPark"
HENTAIPARK_ICON = "https://cdn.jsdelivr.net/gh/twobirdsfly/Hentai-Park@main/assets/branding/app_icon.png"

# 4. Coda 聚合音乐配置
CODA_BUNDLE_ID = "wow.caicai.coda"
CODA_CDN = "https://cdn.jsdelivr.net/gh/Wow-CaiCai/Coda@main"
CODA_ICON = f"{CODA_CDN}/docs/assets/icon.png"
CODA_SCREENSHOTS = [
    f"{CODA_CDN}/site/assets/screenshots/ios/home.png",
    f"{CODA_CDN}/site/assets/screenshots/ios/player.png",
    f"{CODA_CDN}/site/assets/screenshots/ios/lyrics.png",
    f"{CODA_CDN}/site/assets/screenshots/ios/search.png"
]
# ===============================================

def extract_pili_version_and_build(filename: str, fallback_tag: str):
    build_match = re.search(r"\+(\d+)\.ipa$", filename, re.IGNORECASE)
    build_ver = build_match.group(1) if build_match else "1"
    clean_tag = fallback_tag.lstrip("v")
    # 优先使用 Release tag（如 2.2.0.2），避免 PiliPlus 四位小版本更新时
    # IPA 文件名仍为 2.2.0 导致 SideStore 忽略 buildVersion 而只显示 OPEN
    if re.match(r"^\d+(\.\d+)+$", clean_tag):
        return clean_tag, build_ver
    match = re.search(r"PiliPlus_ios_([^+]+)\+(\d+)\.ipa$", filename, re.IGNORECASE)
    if match:
        return match.group(1), match.group(2)
    return clean_tag, build_ver

def parse_semver(ver_str: str) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", ver_str)]

def http_get_json(url: str) -> dict | list:
    headers = {"User-Agent": "AltStore-Updater", "Accept": "application/json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))

def build_piliplus_app():
    url = f"https://api.github.com/repos/{PILI_REPO}/releases?per_page=20"
    releases = http_get_json(url)
    versions = []
    news = []
    for rel in releases:
        if rel.get("draft"): continue
        tag = rel.get("tag_name") or ""
        if not tag: continue

        ipa_asset = next((a for a in rel.get("assets", []) if a.get("name", "").lower().endswith(".ipa")), None)
        if not ipa_asset: continue

        real_version, build_ver = extract_pili_version_and_build(ipa_asset.get("name", ""), tag)
        date_str = rel.get("published_at", "")[:10]
        download_url = f"{IPA_PROXY_PREFIX}{ipa_asset['browser_download_url']}" if IPA_PROXY_PREFIX else ipa_asset['browser_download_url']

        versions.append({
            "version": real_version,
            "buildVersion": build_ver,
            "date": date_str,
            "localizedDescription": (rel.get("body") or "").strip() or "PiliPlus iOS 客户端",
            "downloadURL": download_url,
            "size": ipa_asset.get("size", 0),
            "minOSVersion": "14.0"
        })
        news.append({
            "title": f"PiliPlus {tag.lstrip('v')}",
            "identifier": f"pili-{tag.lstrip('v')}",
            "caption": rel.get("name") or f"Release {tag}",
            "date": date_str,
            "tintColor": "#00AEEF",
            "notify": True,
            "appID": PILI_BUNDLE_ID,
            "url": rel.get("html_url")
        })

    versions.sort(key=lambda v: (parse_semver(v["version"]), int(v.get("buildVersion", 0))), reverse=True)
    return {
        "name": "PiliPlus",
        "bundleIdentifier": PILI_BUNDLE_ID,
        "developerName": "bggRGjQaUbCoE",
        "subtitle": "第三方 Bilibili 客户端",
        "localizedDescription": "PiliPlus iOS 客户端，基于 GitHub Releases 自动同步（国内镜像加速版）",
        "iconURL": PILI_ICON,
        "screenshots": PILI_SCREENSHOTS,
        "tintColor": "#00AEEF",
        "versions": versions
    }, news

def build_zhihu_app():
    source_json = http_get_json(ZHIHU_SOURCE_URL)
    zhihu_app = source_json["apps"][0]

    # 修正路径：补全 src/
    zhihu_app["iconURL"] = "https://cdn.jsdelivr.net/gh/huamurui/zhihu-minus-minus@main/src/assets/images/icon.png"
    zhihu_app["subtitle"] = "轻量、无广告的第三方知乎客户端"

    for v in zhihu_app.get("versions", []):
        raw_url = v.get("downloadURL", "")
        if IPA_PROXY_PREFIX and not raw_url.startswith(IPA_PROXY_PREFIX):
            v["downloadURL"] = f"{IPA_PROXY_PREFIX}{raw_url}"

    news = [
        {
            "title": f"知乎-- {v['version']}",
            "identifier": f"zhihu-{v['version']}",
            "caption": f"Version {v['version']} 发布",
            "date": v.get("date", ""),
            "tintColor": "#0066FF",
            "notify": True,
            "appID": zhihu_app["bundleIdentifier"],
            "url": "https://github.com/huamurui/zhihu-minus-minus/releases"
        }
        for v in zhihu_app.get("versions", [])[:3]
    ]

    return zhihu_app, news

def build_tiebapure_app():
    url = f"https://api.github.com/repos/{TIEBA_REPO}/releases?per_page=15"
    releases = http_get_json(url)
    versions = []
    news = []
    for rel in releases:
        if rel.get("draft"): continue
        tag = rel.get("tag_name") or ""
        version = tag.lstrip("v")
        if not version: continue

        ipa_asset = next((a for a in rel.get("assets", []) if a.get("name", "").lower().endswith(".ipa")), None)
        if not ipa_asset: continue

        date_str = rel.get("published_at", "")[:10]
        download_url = f"{IPA_PROXY_PREFIX}{ipa_asset['browser_download_url']}" if IPA_PROXY_PREFIX else ipa_asset['browser_download_url']

        versions.append({
            "version": version,
            "buildVersion": "1",
            "date": date_str,
            "localizedDescription": (rel.get("body") or "").strip() or "原生 SwiftUI 第三方贴吧客户端",
            "downloadURL": download_url,
            "size": ipa_asset.get("size", 0),
            "minOSVersion": "16.4"
        })
        news.append({
            "title": f"TiebaPure {version}",
            "identifier": f"tieba-{version}",
            "caption": rel.get("name") or f"Release {version}",
            "date": date_str,
            "tintColor": "#4E6EF2",
            "notify": True,
            "appID": TIEBA_BUNDLE_ID,
            "url": rel.get("html_url")
        })

    versions.sort(key=lambda v: parse_semver(v["version"]), reverse=True)
    return {
        "name": "TiebaPure",
        "bundleIdentifier": TIEBA_BUNDLE_ID,
        "developerName": "infinityf4p",
        "subtitle": "第三方百度贴吧客户端",
        "localizedDescription": "原生 SwiftUI 构建的非官方贴吧客户端，支持浏览、搜索、收藏、媒体查看与本地阅读记录（国内镜像加速版）。",
        "iconURL": TIEBA_ICON,
        "tintColor": "#4E6EF2",
        "category": "social",
        "versions": versions
    }, news

def extract_hentaipark_version_and_build(filename: str, fallback_tag: str):
    match = re.search(r"^HentaiPark-(.+?)-(\d+)-ios-.*\.ipa$", filename, re.IGNORECASE)
    if match:
        return match.group(1), match.group(2)
    return fallback_tag.lstrip("v"), "1"

def build_hentaipark_app():
    url = f"https://api.github.com/repos/{HENTAIPARK_REPO}/releases?per_page=20"
    releases = http_get_json(url)
    versions = []
    news = []
    for rel in releases:
        if rel.get("draft"): continue
        tag = rel.get("tag_name") or ""
        if not tag: continue

        ipa_asset = next((a for a in rel.get("assets", []) if a.get("name", "").lower().endswith(".ipa")), None)
        if not ipa_asset: continue

        version, build_ver = extract_hentaipark_version_and_build(ipa_asset.get("name", ""), tag)
        date_str = rel.get("published_at", "")[:10]
        download_url = f"{IPA_PROXY_PREFIX}{ipa_asset['browser_download_url']}" if IPA_PROXY_PREFIX else ipa_asset['browser_download_url']

        versions.append({
            "version": version,
            "buildVersion": build_ver,
            "date": date_str,
            "localizedDescription": (rel.get("body") or "").strip() or "跨平台内容聚合阅读与播放客户端",
            "downloadURL": download_url,
            "size": ipa_asset.get("size", 0),
            "minOSVersion": "15.0"
        })
        news.append({
            "title": f"HentaiPark {version}",
            "identifier": f"hentaipark-{version}",
            "caption": rel.get("name") or f"Release {tag}",
            "date": date_str,
            "tintColor": "#C96442",
            "notify": True,
            "appID": HENTAIPARK_BUNDLE_ID,
            "url": rel.get("html_url")
        })

    versions.sort(key=lambda v: (parse_semver(v["version"]), int(v.get("buildVersion", 0))), reverse=True)
    return {
        "name": "HentaiPark",
        "bundleIdentifier": HENTAIPARK_BUNDLE_ID,
        "developerName": "twobirdsfly",
        "subtitle": "跨平台内容聚合阅读与播放客户端",
        "localizedDescription": "汇聚本子、里番、JAV、写真、视频、小说与游戏的内容聚合客户端，支持跨站检索、收藏追更与离线下载（国内镜像加速版）。",
        "iconURL": HENTAIPARK_ICON,
        "tintColor": "#C96442",
        "category": "entertainment",
        "appPermissions": {
            "entitlements": [],
            "privacy": {
                "NSFaceIDUsageDescription": "Authenticate to unlock HentaiPark.",
                "NSPhotoLibraryAddUsageDescription": "Save the selected page to your photo library."
            }
        },
        "versions": versions
    }, news

def build_coda_app():
    url = f"https://api.github.com/repos/{CODA_REPO}/releases?per_page=20"
    releases = http_get_json(url)
    versions = []
    news = []
    for rel in releases:
        if rel.get("draft"): continue
        tag = rel.get("tag_name") or ""
        if not tag: continue

        ipa_asset = next((a for a in rel.get("assets", []) if a.get("name", "").lower().endswith(".ipa")), None)
        if not ipa_asset: continue

        version = tag.lstrip("v")
        build_ver = "1"
        min_os = "16.0"
        desc = (rel.get("body") or "").strip() or "原生多平台聚合音乐客户端"
        date_str = rel.get("published_at", "")[:10]

        altstore_asset = next((a for a in rel.get("assets", []) if a.get("name", "").lower() == "altstore.json"), None)
        if altstore_asset:
            try:
                meta = http_get_json(altstore_asset["browser_download_url"])
                meta_ver = meta["apps"][0]["versions"][0]
                version = meta_ver.get("version") or version
                build_ver = str(meta_ver.get("buildVersion") or build_ver)
                min_os = meta_ver.get("minOSVersion") or min_os
                desc = (meta_ver.get("localizedDescription") or "").strip() or desc
                date_str = meta_ver.get("date") or date_str
            except Exception as exc:
                print(f"警告: 读取 Coda {tag} altstore.json 失败，使用 Release 回退信息: {exc}")

        download_url = f"{IPA_PROXY_PREFIX}{ipa_asset['browser_download_url']}" if IPA_PROXY_PREFIX else ipa_asset['browser_download_url']
        ver_entry = {
            "version": version,
            "buildVersion": build_ver,
            "date": date_str,
            "localizedDescription": desc,
            "downloadURL": download_url,
            "size": ipa_asset.get("size", 0),
            "minOSVersion": min_os
        }
        versions.append(ver_entry)
        news.append({
            "title": f"Coda {version}",
            "identifier": f"coda-{version}",
            "caption": rel.get("name") or f"Release {tag}",
            "date": date_str,
            "tintColor": "#EC4949",
            "notify": True,
            "appID": CODA_BUNDLE_ID,
            "url": rel.get("html_url")
        })

    versions.sort(key=lambda v: (parse_semver(v["version"]), int(v.get("buildVersion", 0))), reverse=True)
    return {
        "name": "Coda",
        "bundleIdentifier": CODA_BUNDLE_ID,
        "developerName": "Wow-CaiCai",
        "subtitle": "原生多平台聚合音乐客户端",
        "localizedDescription": "原生播放、歌词与歌单管理。在「设置 › 插件」安装插件后接入多平台音乐服务，可用功能由插件决定。安装前需对 IPA 签名（国内镜像加速版）。",
        "iconURL": CODA_ICON,
        "screenshots": CODA_SCREENSHOTS,
        "tintColor": "#EC4949",
        "category": "entertainment",
        "appPermissions": {
            "entitlements": [],
            "privacy": {
                "NSPhotoLibraryAddUsageDescription": "用于将听歌报告图片存储到照片。"
            }
        },
        "versions": versions
    }, news

def main():
    print("正在拉取 PiliPlus...")
    pili_app, pili_news = build_piliplus_app()

    print("正在拉取 知乎--...")
    zhihu_app, zhihu_news = build_zhihu_app()

    print("正在拉取 TiebaPure...")
    tieba_app, tieba_news = build_tiebapure_app()

    print("正在拉取 HentaiPark...")
    hentaipark_app, hentaipark_news = build_hentaipark_app()

    print("正在拉取 Coda...")
    coda_app, coda_news = build_coda_app()

    # 1. 生成聚合源 apps.json
    combined_source = {
        "name": SOURCE_NAME,
        "identifier": SOURCE_IDENTIFIER,
        "subtitle": "精选 iOS 应用国内镜像加速源",
        "description": "专为 SideStore 与 LiveContainer 适配的聚合加速源",
        "iconURL": PILI_ICON,
        "apps": [pili_app, zhihu_app, tieba_app, hentaipark_app, coda_app],
        "news": sorted(pili_news + zhihu_news + tieba_news + hentaipark_news + coda_news, key=lambda n: n["date"], reverse=True)
    }
    with open("apps.json", "w", encoding="utf-8") as f:
        json.dump(combined_source, f, indent=2, ensure_ascii=False)

    # 2. 单独生成 zhihu.json
    zhihu_source = {
        "name": "知乎-- (国内镜像源)",
        "identifier": "com.huamu013.ZhihuMinusMinus.source",
        "subtitle": "轻量、无广告的第三方知乎客户端",
        "iconURL": zhihu_app["iconURL"],
        "apps": [zhihu_app],
        "news": zhihu_news
    }
    with open("zhihu.json", "w", encoding="utf-8") as f:
        json.dump(zhihu_source, f, indent=2, ensure_ascii=False)

    # 3. 单独生成 tieba.json
    tieba_source = {
        "name": "TiebaPure (国内镜像源)",
        "identifier": "com.infinityf4p.TiebaPure.source",
        "subtitle": "原生 SwiftUI 百度贴吧客户端",
        "iconURL": TIEBA_ICON,
        "apps": [tieba_app],
        "news": tieba_news
    }
    with open("tieba.json", "w", encoding="utf-8") as f:
        json.dump(tieba_source, f, indent=2, ensure_ascii=False)

    # 4. 单独生成 piliplus.json
    pili_source = {
        "name": "PiliPlus (国内镜像源)",
        "identifier": "com.example.piliplus.source",
        "subtitle": "第三方 Bilibili 客户端",
        "iconURL": PILI_ICON,
        "apps": [pili_app],
        "news": pili_news
    }
    with open("piliplus.json", "w", encoding="utf-8") as f:
        json.dump(pili_source, f, indent=2, ensure_ascii=False)

    # 5. 单独生成 hentaipark.json
    hentaipark_source = {
        "name": "HentaiPark (国内镜像源)",
        "identifier": "com.hentaipark.hentaiPark.source",
        "subtitle": "跨平台内容聚合阅读与播放客户端",
        "iconURL": HENTAIPARK_ICON,
        "apps": [hentaipark_app],
        "news": hentaipark_news
    }
    with open("hentaipark.json", "w", encoding="utf-8") as f:
        json.dump(hentaipark_source, f, indent=2, ensure_ascii=False)

    # 6. 单独生成 coda.json
    coda_source = {
        "name": "Coda (国内镜像源)",
        "identifier": "wow.caicai.coda.source",
        "subtitle": "原生多平台聚合音乐客户端",
        "iconURL": CODA_ICON,
        "apps": [coda_app],
        "news": coda_news
    }
    with open("coda.json", "w", encoding="utf-8") as f:
        json.dump(coda_source, f, indent=2, ensure_ascii=False)

    print("已成功更新 apps.json, zhihu.json, tieba.json, piliplus.json, hentaipark.json 和 coda.json！")

if __name__ == "__main__":
    main()
