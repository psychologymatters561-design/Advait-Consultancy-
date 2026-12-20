#!/usr/bin/env python3
"""Static site builder for advaitconsultancy.in.

Content lives in _src/content/*.txt: a short header (key: value lines), a line
with ---, then a light markup body. Run `python3 _src/build.py`. It writes every
page, sitemap.xml, assets/contours.svg and _src/REPORT.md, then prints the QA
results. Existing /notes/ and /desk/ pages are never written to.
Jekyll skips folders that start with an underscore, so _src never ships.
"""
import hashlib, html, json, math, pathlib, re, sys
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "_src" / "content"
SITE = "https://advaitconsultancy.in"
TODAY = "2026-12-20"
WHATSAPP = "919650650178"
EMAIL = "advisory@advaitconsultancy.in"
OG = SITE + "/og.png"

SERVICES = [
    ("landowner-advisory", "Landowner advisory", "Landowner-side counsel on joint development, collaboration and sale."),
    ("land-acquisition", "Land acquisition", "Client-side sourcing, diligence and structuring."),
    ("permission", "Permission", "Change of land use, non-agricultural declaration and approvals strategy."),
    ("value-design", "Value design", "What the land should become, who runs it, and how it is governed."),
    ("family-land", "Family land", "Stewardship of inherited and multi-heir holdings."),
    ("nri-land", "NRI land counsel", "Land counsel for NRIs from North Indian families."),
    ("sale-mandates", "Sale mandates", "Phased sale of land and income assets, run for the owner."),
    ("income-assets", "Income assets", "Pre-leased offices, retail and warehouses, read for the buyer."),
    ("residential-investment", "Residential investment", "Buyer-side counsel on high-rise and residential holdings."),
    ("business-sites", "Business sites", "Factory, warehouse and office sites: where, lease or own, and on what terms."),
]
MKT = [
    ("strategy", "Strategy and brand", "Positioning, the hero product, the offer and the identity."),
    ("websites", "Websites that sell", "Direct-to-customer websites, landing pages and search visibility."),
    ("advertising", "Advertising", "Meta and Google ads, and lead generation for high-ticket products."),
    ("creative", "Creative", "Ad creatives, product films, social content and sales material."),
    ("retention", "Retention and sales systems", "WhatsApp commerce, lead tracking and the second sale."),
]
REGIONS = [
    ("gurugram", "Gurugram"), ("delhi", "Delhi"), ("noida-greater-noida", "Noida / Greater Noida"),
    ("faridabad", "Faridabad"), ("sohna", "Sohna"), ("sonipat", "Sonipat"), ("panipat", "Panipat"),
    ("karnal", "Karnal"), ("panchkula-tricity", "Panchkula / Tricity"),
    ("yamuna-expressway", "Yamuna Expressway"), ("himachal", "Himachal Pradesh"),
]
# The thirteen equal places of brief section 4, in its order. None is highlighted.
STRIP = [
    ("Delhi", "/regions/delhi/"), ("Gurugram", "/regions/gurugram/"),
    ("Dwarka Expressway", "/regions/gurugram/#dwarka-expressway"),
    ("Southern Peripheral Road", "/regions/gurugram/#southern-peripheral-road"),
    ("Sohna", "/regions/sohna/"), ("Faridabad", "/regions/faridabad/"),
    ("Noida / Greater Noida", "/regions/noida-greater-noida/"),
    ("Yamuna Expressway", "/regions/yamuna-expressway/"), ("Sonipat", "/regions/sonipat/"),
    ("Panipat", "/regions/panipat/"), ("Karnal", "/regions/karnal/"),
    ("Panchkula / Chandigarh Tricity", "/regions/panchkula-tricity/"),
    ("Himachal Pradesh", "/regions/himachal/"),
]
DEVS = [("dlf", "DLF"), ("godrej-properties", "Godrej Properties"), ("m3m", "M3M"),
        ("signature-global", "Signature Global"), ("max-estates", "Max Estates")]

FEES_M = [
    ("Product Read", "Free", "One product, read in writing. No obligation, no follow-up pitch."),
    ("Strategy and build", "Fixed fee", "Quoted per project. Agreed in writing before work begins."),
    ("Growth", "Monthly", "Ads, creative and the weekly read. No long lock-in."),
    ("Ad spend", "Yours, direct", "Paid from your card to Meta or Google. Never marked up."),
]
FEES = [
    ("Ground Session", "₹15,000", "60–75 minutes. Credited in full against any mandate."),
    ("Land Value Brief", "from ₹75,000", "One parcel, read properly. Credited."),
    ("Mandate", "1–2%", "Of transaction value, minimum ₹2 lakh. Agreed in writing before work begins."),
    ("Value design", "Shared upside", "Above the return you agree with us. Agreed per project."),
]

PRINCIPAL = [
    "I have worked in real estate since 2021 — Delhi, Gurugram, Noida, Faridabad, Panipat, Panchkula. I watched families hold the right land for years and do nothing with it, waiting for someone else's expressway to give it a value.",
    "Land is the one asset in India most people own without a plan. Advait exists to give it one: read where the country is building, secure what the land is allowed to become, and design something on it worth travelling to.",
    "Alongside land, I built a product brand of my own and sold it online, directly, at a price no marketplace would have allowed. That is where the marketing practice comes from. The website is the salesman: if it communicates well, it sells. If it only looks good, it doesn't.",
    "I have acted for investors under power of attorney. Their names stay with them, as yours would. Discretion here is not a policy. It is the service.",
    "We will not be the right counsel for most people who write to us. That is not a posture. It is how the work stays good.",
]

PRINCIPAL_M = [
    "Before I offered this to anyone, I built a product brand of my own and sold it online, directly, at a price a marketplace would never have allowed. That taught me the idea this practice is built on: the website is the salesman. If it communicates well, it sells. If it only looks good, it doesn't.",
    "Most manufacturers I meet make something better than the way it is sold. The product is honest. The selling is borrowed from a distributor, a dealer or a listing that looks like every other.",
    "I take one product at a time, because one product done properly teaches more than ten done loosely. I work with few brands, one per category in a market, and I keep their numbers to myself.",
    "Advait means not-two. In land, the owner and the asset are one. Here it means the maker and the buyer, with nobody in between.",
]

# Each item: (name, one line, bullets, url, link text)
CATALOGUE = {
    "re": ("Practice I · Real estate", [
        ("For those who hold land",
         "Land that has waited, a developer at the door, heirs who disagree, a permission that will not move.",
         [
             ("Landowner advisory", "Joint development, collaboration or outright sale, weighed for the owner alone.",
              ["Developer offers read and compared side by side", "Revenue share against area share, in numbers",
               "Approvals and timeline risk mapped before you sign", "Terms negotiated for the landowner only"],
              "/services/landowner-advisory/", "Read the service"),
             ("Permission", "What the land may become, and the cleanest route to it, with your lawyers.",
              ["Change of land use routes in Haryana", "Non-agricultural declaration in Uttar Pradesh",
               "Lease and joint structures where sale is restricted", "Approvals sequence and file readiness"],
              "/services/permission/", "Read the service"),
             ("Value design", "What the land should become, who runs it, and how the family stays in control.",
              ["Purpose tested against the arithmetic first", "Light stays, gathering and sport grounds",
               "Operator selection and agreements", "Governance the next generation can run"],
              "/services/value-design/", "Read the service"),
             ("Family land", "Inherited and multi-heir holdings, brought to one map and one plan.",
              ["Every parcel and paper in one place", "Each heir's options set out evenly",
               "Coordinated with the family's own lawyers", "A plan to hold, design, divide or sell"],
              "/services/family-land/", "Read the service"),
             ("Sale mandates", "When selling is the right answer: land and income assets sold in phases, for the owner.",
              ["A price read before any number is spoken", "Phasing that keeps the strongest land for later",
               "Information pack and a screened buyer list", "Offers negotiated, papers ready before buyers arrive"],
              "/services/sale-mandates/", "Read the service"),
         ]),
        ("For those who buy and invest",
         "Capital that is ready, and a market where every option looks like someone else's sales pitch.",
         [
             ("Land acquisition", "Land sourced to your brief, read layer by layer before you commit.",
              ["Parcels sourced against a written brief", "Records and title checked with counsel",
               "Ceiling, zoning and access verified", "Structure and stamp duty planned with your accountant"],
              "/services/land-acquisition/", "Read the service"),
             ("Income assets", "Pre-leased offices, retail and warehouses, read for the tenant, the lease and the exit.",
              ["Tenant strength and lock-in read properly", "Rent escalation and yield on your real cost",
               "Building, title and approvals diligence", "A resale view before you buy"],
              "/services/income-assets/", "Read the service"),
             ("Residential investment", "High-rise and residential holdings, judged from the buyer's side only.",
              ["Developer track record and project registration read", "Launch price against resale evidence",
               "Payment plan and delivery risk", "When to hold, and when to sell"],
              "/services/residential-investment/", "Read the service"),
             ("NRI land counsel", "Land in India for families who live abroad, handled without guesswork.",
              ["What NRIs may and may not hold", "Power of attorney done properly",
               "Repatriation of sale proceeds, with your CA", "One point of contact on the ground"],
              "/services/nri-land/", "Read the service"),
         ]),
        ("For businesses",
         "A factory, a warehouse or an office: where it should be, and whether to lease or own.",
         [
             ("Business sites", "Location, lease-or-own and terms for factories, warehouses and offices.",
              ["Shortlist by access, labour and approvals", "Lease against ownership, compared in numbers",
               "Industrial authority plots and their transfer rules", "Lease terms negotiated for the occupier"],
              "/services/business-sites/", "Read the service"),
             ("Holdings review", "Every property a family or business owns, read as one portfolio.",
              ["What each holding earns and costs", "What to hold, design, lease or sell",
               "Paper gaps found before they become disputes", "A written plan, in order of priority"],
              "/engage/", "Start with six questions"),
         ]),
        ("Research and second opinions",
         "Before any mandate, the reading. Much of it is published, so you can judge the counsel first.",
         [
             ("Ground Session", "Sixty to seventy-five minutes on your land, your paper and your options.",
              ["On the land, at your premises, or by video", "Your problem read honestly, including \"wait\"",
               "Fee credited in full against any mandate"],
              "/engage/", "Before we speak"),
             ("Land Value Brief", "One parcel, read properly, in writing: access, permission and purpose.",
              ["What reaches the land, and what is only announced", "What it may become, and the route",
               "What it should become, tested against the arithmetic"],
              "/approach/", "Read the approach"),
             ("Corridor research", "Sourced notes on infrastructure and land, and a working desk for master plans.",
              ["Corridor Notes, data-led and dated", "The Corridor Desk for reading sectors",
               "The Developer Atlas, from the landowner's side"],
              "/notes/", "Read the notes"),
         ]),
    ]),
    "mk": ("Practice II · Marketing", [
        ("Strategy and brand",
         "Before a single ad: what you are selling, to whom, at what price, and why it is better.",
         [
             ("Brand strategy and positioning", "The one thing your brand stands for, said so a buyer believes it.",
              ["The buyer your product is truly for", "The promise only you can make",
               "Proof that makes the promise believable", "Words your sales team can repeat"],
              "/marketing/strategy/", "Read the service"),
             ("Hero product and offer", "One product chosen to lead, priced and packaged to sell direct.",
              ["The product with the margin and the story", "Price set so dealers are not undercut",
               "Bundles, warranty and trial terms that remove doubt", "The offer tested before money is spent"],
              "/marketing/strategy/#the-hero-product", "Read the service"),
             ("Market and competitor reads", "What buyers already believe, and what your competitors' ads are doing.",
              ["Competitor ads read from the public ad library", "Marketplace reviews mined for real objections",
               "Price ladders across the category", "Gaps nobody is speaking to"],
              "/marketing/strategy/#market-and-competitor-reads", "Read the service"),
             ("Brand identity", "Name, mark, type and colour that look like a brand people trust.",
              ["Naming, when the product needs its own name", "Logo, type and colour system",
               "Packaging and label direction", "A short brand book your team can follow"],
              "/marketing/strategy/#brand-identity", "Read the service"),
         ]),
        ("Websites that sell",
         "The website is the salesman. We write it to close, then build it to load fast on any phone.",
         [
             ("Direct-to-customer websites", "A store for your hero product on your own domain, written to sell.",
              ["Copy written before design, around the buyer's doubts", "Payment, cash on delivery and WhatsApp ordering",
               "Reviews, warranty and delivery promises where doubt arises", "Fast on the phones your buyers actually use"],
              "/marketing/websites/", "Read the service"),
             ("Campaign landing pages", "One page for one ad, one offer and one action.",
              ["A page matched to each campaign's promise", "Forms and WhatsApp paths for enquiries",
               "Variants tested against each other", "Tracking that shows which page earned the order"],
              "/marketing/websites/#campaign-landing-pages", "Read the service"),
             ("Search and AI visibility", "Found on Google, and in the answers AI assistants give.",
              ["Technical search health, fixed at the root", "Pages for what buyers actually search",
               "Structured data so machines read you correctly", "Local presence for factory and showroom"],
              "/marketing/websites/#search-and-ai-visibility", "Read the service"),
         ]),
        ("Advertising",
         "Ads that stop the right person, not everyone, and a weekly read of what the money did.",
         [
             ("Meta ads", "Facebook and Instagram campaigns built around the hero product.",
              ["Creative, copy and audiences planned together", "Test budgets first, scale only what sells",
               "Retargeting for the buyer who left", "Pixel and conversion tracking set up properly"],
              "/marketing/advertising/", "Read the service"),
             ("Google Search and Shopping", "Ads in front of people already searching for what you make.",
              ["Search campaigns on buying intent", "Shopping feeds for product listings",
               "Waste cut weekly from search terms", "Budgets split by what returns orders"],
              "/marketing/advertising/#google-search-and-shopping", "Read the service"),
             ("Lead generation", "For high-ticket and business-to-business products that sell after a conversation.",
              ["Lead forms that ask the qualifying questions", "Every lead answered fast, on WhatsApp",
               "Leads scored so the sales team calls the right ones first", "Cost per real conversation, not per click"],
              "/marketing/advertising/#lead-generation", "Read the service"),
         ]),
        ("Creative",
         "The pictures, films and words that do the selling before anyone reads the page.",
         [
             ("Ad creatives and product films", "Images and short films that show why your product is better.",
              ["Hooks written for the first three seconds", "Product films and demonstrations",
               "Many variants, so the market chooses the winner", "Made in weeks, not months"],
              "/marketing/creative/", "Read the service"),
             ("Social content", "A steady, believable presence where your buyers already spend time.",
              ["A monthly plan tied to what is selling", "Posts, reels and stories in your voice",
               "Customer stories, with their consent", "Answers to the questions buyers keep asking"],
              "/marketing/creative/#social-content", "Read the service"),
             ("Pitch decks and sales material", "Decks, catalogues and leave-behinds for dealers, buyers and partners.",
              ["Dealer and distributor presentations", "Catalogues and product sheets",
               "Investor and partner decks", "One story, told the same way everywhere"],
              "/marketing/creative/#pitch-decks-and-sales-material", "Read the service"),
         ]),
        ("Retention and sales systems",
         "The first order pays for the ad. The second order is where the profit is.",
         [
             ("WhatsApp commerce", "Ordering, confirmations and follow-ups on the app your buyers already use.",
              ["Order and delivery updates on WhatsApp", "Abandoned orders followed up politely",
               "Catalogue and quick replies for common questions", "Broadcasts only to people who said yes"],
              "/marketing/retention/", "Read the service"),
             ("Lead tracking and CRM", "Every enquiry recorded, followed and counted, so none goes quiet.",
              ["One place for every lead and its source", "Follow-up reminders for the sales team",
               "Weekly numbers: leads, calls, orders", "Simple enough that it is actually used"],
              "/marketing/retention/#lead-tracking-and-crm", "Read the service"),
             ("Reviews and the second sale", "Reviews that answer doubt, and buyers who come back.",
              ["Reviews asked for at the right moment", "Unhappy buyers heard before they post",
               "Care tips, refills and accessories offered", "Referrals from customers who mean it"],
              "/marketing/retention/#reviews-and-the-second-sale", "Read the service"),
         ]),
    ]),
}

FOOT_LINE = "Holding land, or building a brand? <em>We should speak.</em>"
CLOSE_LINE = "Found something here that touches your land? Bring us the problem; we'll work out the best answer."
LEGAL = ("Advait Consultancy publishes general information on this site. It is not investment, legal or tax advice, "
         "and no advisory relationship exists until a mandate is signed. Illustrations show logic, not forecasts. "
         "Real estate is illiquid and its value can fall. Advertising results vary and are never promised. "
         "Nothing here is an offer or solicitation to invest.")

BANNED = ["luxury", "luxurious", "premium", "exclusive", "elite", "ultra", "world-class", "best-in-class", "best",
          "top", "leading", "#1", "guaranteed", "assured", "high returns", "ROI", "hot", "prime", "dream", "booking",
          "book now", "hurry", "limited offer", "don't miss", "HNI", "UHNI", "wealthy", "rich", "old money", "affluent",
          "rare opportunity", "unmatched", "unparalleled", "seamless", "curated", "bespoke", "elevate", "unlock", "journey"]
# Stock and AI-tell words from the copy gate. "working landscapes" is a named brand category, so it is allowed.
TELLS = ["leverage", "empower", "robust", "actionable", "data-driven", "solutions", "testament", "delve", "landscape"]

TV = []      # (page path, note) for every TODO-VERIFY marker
FAQS = {}    # page path -> [(q, a)]


def wa(text):
    return f"https://wa.me/{WHATSAPP}?text={quote(text)}"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def link(text, url):
    ext = url.startswith("http")
    rel = ' rel="noopener"' if ext else ""
    return f'<a href="{url}"{rel}>{text}</a>'


def inline(s, page):
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: link(m.group(1), m.group(2)), s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)

    def tv(m):
        TV.append((page, html.unescape(m.group(1).strip())))
        return "<!-- TODO-VERIFY -->"
    return re.sub(r"\{tv:([^}]*)\}", tv, s)


MK_WA = "Hello Advait. I would like the free growth audit for my brand."
MK_READ = "/marketing/#growth-audit"


def btns(primary=True, wa_text="Hello Advait. I would like to bring a question about land.", mk=False):
    if mk:
        return (f'<a class="btn btn-solid" href="{MK_READ}">Get the free growth audit →</a>'
                f' <a class="btn btn-line" href="{wa(MK_WA)}" data-wa="{html.escape(MK_WA)}">Write on WhatsApp</a>')
    out = '<a class="btn btn-solid" href="/engage/">Start a conversation →</a>'
    return out + f' <a class="btn btn-line" href="{wa(wa_text)}" data-wa="{html.escape(wa_text)}">Write on WhatsApp</a>'


# ---------- components ----------

def fee_cells(rows):
    return "".join(
        f'<div class="fee"><p class="mono">{n}</p><p class="fee-fig">{f}</p><p class="small">{t}</p></div>'
        for n, f, t in rows)


def c_fees():
    return (f'<div class="cells c4 rv">{fee_cells(FEES)}</div>'
            '<div class="honest rv"><p class="mono">The honest version</p>'
            '<p>Yes, the mandate fee is a percentage. The difference is who pays it: only our client, agreed in writing, before we begin.</p></div>')


def c_mfees():
    return (f'<div class="cells c4 rv">{fee_cells(FEES_M)}</div>'
            '<div class="honest rv"><p class="mono">Why there is no price list</p>'
            '<p>A mattress and a cooktop do not cost the same to sell. You get one written number before any work begins, and it does not move.</p></div>')


def c_bothfees():
    return ('<div class="fees2">'
            '<div class="fees2-col"><p class="mono fees2-h">I · Real estate</p>'
            f'<div class="cells c2 rv">{fee_cells(FEES)}</div>'
            '<div class="honest rv"><p class="mono">The honest version</p><p>The mandate fee is a percentage. The difference is who pays it: only our client, agreed in writing, before we begin.</p></div></div>'
            '<div class="fees2-col"><p class="mono fees2-h">II · Marketing</p>'
            f'<div class="cells c2 rv">{fee_cells(FEES_M)}</div>'
            '<div class="honest rv"><p class="mono">Why there is no price list</p><p>Every product costs something different to sell. You get one written number first, and it does not move.</p></div></div>'
            '</div>')


def c_regions():
    items = "".join(f'<li><a href="{u}"><span class="mono">{i:02d}</span>{n}</a></li>' for i, (n, u) in enumerate(STRIP, 1))
    items += '<li class="all"><a href="/regions/">All regions →</a></li>'
    return f'<ul class="strip rv" role="list">{items}</ul>'


def c_principal():
    paras = "".join(f"<p>{p}</p>" for p in PRINCIPAL)
    return ('<div class="note-grid rv"><figure class="portrait">'
            '<img src="/assets/arjun-dixit.webp" alt="Arjun Dixit, Principal of Advait, New Delhi" width="640" height="640" loading="lazy" decoding="async"></figure>'
            f'<div class="letter">{paras}<p class="sign">— Arjun Dixit · Principal · New Delhi</p></div></div>')


def c_study():
    return ('<form class="study rv" data-study>'
            '<label for="study-email" class="mono">The monthly study, by email</label>'
            '<div class="study-row"><input id="study-email" name="email" type="email" autocomplete="email" required '
            'placeholder="name@family-office.in"><button class="btn btn-solid" type="submit">Send it to me →</button></div>'
            '<p class="small" data-status role="status">One study a month. No offers, no pitches. Leave whenever you like.</p></form>')


def c_services():
    cells = "".join(f'<a class="card" href="/services/{s}/"><h3>{n}</h3><p>{d}</p><span class="arrow">Read →</span></a>'
                    for s, n, d in SERVICES)
    return f'<div class="cells c3 rv">{cells}</div>'


def c_mservices():
    cells = "".join(f'<a class="card" href="/marketing/{s}/"><p class="mono">{i:02d}</p><h3>{n}</h3><p>{d}</p><span class="arrow">Read →</span></a>'
                    for i, (s, n, d) in enumerate(MKT, 1))
    return f'<div class="cells c3 rv">{cells}</div>'


def c_principal_m():
    return ('<div class="note-grid rv"><figure class="portrait">'
            '<img src="/assets/arjun-dixit.webp" alt="Arjun Dixit, Principal of Advait, New Delhi" width="640" height="640" loading="lazy" decoding="async"></figure>'
            '<div class="letter">' + "".join(f"<p>{x}</p>" for x in PRINCIPAL_M) +
            '<p class="sign">Arjun Dixit · Principal · New Delhi</p></div></div>')


def c_catalogue(key):
    label, groups = CATALOGUE[key]
    total = sum(len(g[2]) for g in groups)
    nav, body, n = [], [], 0
    for gi, (gname, gdesc, items) in enumerate(groups):
        letter = "ABCDEFG"[gi]
        gid = f"{key}-{slug(gname)}"
        nav.append(f'<li><a href="#{gid}" data-cat-link><span class="mono">{letter}</span>{gname}</a></li>')
        cards = []
        for k, (name, line, bullets, url, cta) in enumerate(items):
            n += 1
            lis = "".join(f"<li>{inline(b, '/')}</li>" for b in bullets)
            link_ = f'<a class="svc-a" href="{url}">{cta} →</a>' if url else ""
            cards.append(f'<article class="svc rv" style="--i:{k}" data-n="{n:02d}">'
                         f'<p class="svc-n mono">{n:02d}</p><h3>{inline(name, "/")}</h3>'
                         f'<p class="svc-l">{inline(line, "/")}</p><ul class="svc-b">{lis}</ul>{link_}</article>')
        body.append(f'<div class="cat-group" id="{gid}" data-cat-group data-name="{html.escape(gname)}">'
                    f'<div class="cat-gh rv"><p class="mono"><span>{letter}</span> · {gname}</p><p class="cat-gd">{inline(gdesc, "/")}</p></div>'
                    f'<div class="cat-grid">{"".join(cards)}</div></div>')
    return (f'<div class="cat cat-{key}" data-cat>'
            f'<aside class="cat-side"><p class="mono cat-kick">{label}</p>'
            f'<p class="cat-count" aria-hidden="true"><span data-cat-n>01</span><i>/ {total:02d}</i></p>'
            f'<p class="cat-cur" data-cat-cur aria-hidden="true">{groups[0][0]}</p>'
            f'<ol class="cat-nav" role="list">{"".join(nav)}</ol>'
            '<div class="cat-prog" aria-hidden="true"><span data-cat-prog></span></div></aside>'
            f'<div class="cat-main">{"".join(body)}</div></div>')


def c_practices():
    re_n = sum(len(g[2]) for g in CATALOGUE["re"][1])
    mk_n = sum(len(g[2]) for g in CATALOGUE["mk"][1])
    return ('<div class="prac" data-prac>'
            '<svg class="prac-line" viewBox="0 0 1000 120" preserveAspectRatio="none" fill="none" aria-hidden="true">'
            '<path pathLength="1" d="M500 0 V40 C500 80 250 70 250 120"/><path pathLength="1" d="M500 0 V40 C500 80 750 70 750 120"/></svg>'
            '<div class="prac-grid">'
            '<a class="prac-card rv" href="#real-estate" style="--i:0"><p class="mono">Practice I · Real estate</p>'
            '<h3>Land and property, read from one side of the table.</h3>'
            '<p>For families who hold land, people who buy and sell it, and businesses that need a site.</p>'
            f'<p class="prac-n mono">{re_n} services · four groups</p><span class="arrow">See every real estate service ↓</span></a>'
            '<a class="prac-card prac-ink rv" href="#marketing" style="--i:1"><p class="mono">Practice II · Marketing</p>'
            '<h3>Products, sold direct, with nobody in between.</h3>'
            '<p>For manufacturers and brand owners who make something well and want it to sell.</p>'
            f'<p class="prac-n mono">{mk_n} services · five groups</p><span class="arrow">See every marketing service ↓</span></a>'
            '</div></div>')


def c_chain():
    nodes = [("Your factory", "end"), ("Distributor", "mid"), ("Wholesaler", "mid"), ("Dealer", "mid"),
             ("Marketplace", "mid"), ("Your customer", "end")]
    lis = "".join(f'<li class="ch-{k}"><span class="ch-dot"></span><span class="ch-t">{t}</span></li>' for t, k in nodes)
    return ('<div class="chain" data-chain><div class="chain-stick">'
            f'<ol class="chain-row" role="list">{lis}</ol>'
            '<div class="chain-cap"><p class="ch-a">Four hands between you and the person who uses what you make. Each one takes margin, and none of them explains why yours is better.</p>'
            '<p class="ch-b">One line. Your product, your price, your story, told directly to the buyer.</p></div>'
            '</div></div>')


def c_mform():
    return ('<form class="mform rv" data-mform novalidate>'
            '<div class="mform-grid">'
            '<label><span class="mono">Your name</span><input name="name" autocomplete="name" required></label>'
            '<label><span class="mono">Brand</span><input name="brand" autocomplete="organization" required></label>'
            '<label class="wide"><span class="mono">One product, with a link if it sells online</span><input name="product" required></label>'
            '<label><span class="mono">WhatsApp number</span><input name="phone" type="tel" autocomplete="tel" inputmode="tel" required></label>'
            '<label><span class="mono">Where it sells today</span><select name="channel"><option>Dealers and distributors</option><option>Amazon or Flipkart</option><option>Our own website</option><option>A mix of these</option><option>Not selling yet</option></select></label>'
            '</div>'
            '<div class="btns"><button class="btn btn-solid" type="submit">Send for a free read →</button>'
            f'<a class="btn btn-line" href="{wa(MK_WA)}" data-wa="{html.escape(MK_WA)}">Write on WhatsApp</a></div>'
            '<p class="small" data-status role="status">We reply on WhatsApp. Your details are used for this read and nothing else.</p></form>')


def c_mcta():
    return f'<div class="cta-block rv"><div class="btns">{btns(mk=True)}</div></div>'


def c_regionlist():
    cells = "".join(f'<a class="card" href="/regions/{s}/"><span class="mono">{i:02d}</span><h3>{n}</h3><span class="arrow">Read →</span></a>'
                    for i, (s, n) in enumerate(REGIONS, 1))
    return f'<div class="cells c3 rv">{cells}</div>'


def c_atlas():
    items = "".join(f'<li><a href="/developers/{s}/">{n} and land in North India</a><span class="small">An independent landowner\'s read</span></li>'
                    for s, n in DEVS)
    return f'<ul class="index rv" role="list">{items}</ul>'


def c_engage():
    return ('<div class="eng" data-engage>'
            '<div class="eng-bar" aria-hidden="true"><span></span></div>'
            '<p class="mono eng-count" aria-live="polite">Six questions</p>'
            '<div class="eng-stage"><p>Six short questions, one at a time. Your answers stay in your browser unless you choose to send them.</p>'
            '<button class="btn btn-solid" type="button" data-start>Begin →</button></div>'
            '<noscript><p>These questions need JavaScript. You can write to us directly instead: '
            f'<a href="{wa("Hello Advait. I would like to speak about land.")}">WhatsApp</a> or <a href="mailto:{EMAIL}">{EMAIL}</a>.</p></noscript>'
            '</div>')



# ---------- v3: two practices, visual components ----------

GROWTH = [
    # slug, name, one line, icon
    ("brand-strategy", "Brand strategy", "What you stand for, who it is for, and why you win.", "target"),
    ("brand-identity", "Identity and design systems", "A look, a voice and a system the whole company can use.", "grid"),
    ("websites", "Websites", "Websites written and built to convert, not just to impress.", "window"),
    ("search", "SEO, AEO and GEO", "Found on Google, and cited in the answers AI gives.", "search"),
    ("performance-marketing", "Performance marketing", "Meta, Google and LinkedIn ads, judged by revenue.", "chart"),
    ("content", "Content and creative", "Films, campaigns and social that make a brand felt.", "play"),
    ("growth-consulting", "Growth consulting", "Go-to-market, D2C, CRM and a fractional CMO.", "nodes"),
]

ICONS = {
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    "grid": '<rect x="3.5" y="3.5" width="7" height="7"/><circle cx="17" cy="7" r="3.5"/><path d="M7 13.5l3.5 7h-7z"/><rect x="13.5" y="13.5" width="7" height="7" rx="3.5"/>',
    "window": '<rect x="3" y="4.5" width="18" height="15" rx="1"/><path d="M3 8.5h18M6 6.5h.01M8.5 6.5h.01M7 12h6M7 15h10"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5M18.5 3.5v3M17 5h3"/>',
    "chart": '<path d="M3.5 20.5h17M6 17v-4M10 17v-7M14 17v-5M18 17V6M5 10.5l5-4 4 3 5-5.5"/>',
    "play": '<rect x="3" y="5" width="18" height="14" rx="1"/><path d="M10 9.2v5.6l4.6-2.8z"/>',
    "nodes": '<circle cx="12" cy="5" r="2.2"/><circle cx="5" cy="18" r="2.2"/><circle cx="19" cy="18" r="2.2"/><circle cx="12" cy="12.5" r="1.6"/><path d="M12 7.2v3.7M10.7 13.4l-4.2 3.2M13.3 13.4l4.2 3.2"/>',
    "land": '<path d="M3 18.5c3-4 6-6 9-6s6 2 9 6M3 14c2.5-3 5-4.5 7.5-4.5M12 9.5l2-5 2 5"/>',
}


def icon(k, cls="ico"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[k]}</svg>')


# audience -> (tab label, line, [(service name, line, url)])
REAUD = [
    ("Landowners", "Land that waits, a developer at the door, a permission that will not move.", [
        ("Landowner advisory", "Joint development or sale, weighed for the owner alone.", "/services/landowner-advisory/"),
        ("Permission", "Change of land use and approvals, planned with your lawyers.", "/services/permission/"),
        ("Value design", "What the land should become while the corridor matures.", "/services/value-design/"),
        ("Sale mandates", "Land and income assets sold in phases, for the owner.", "/services/sale-mandates/"),
    ]),
    ("Buyers and investors", "Capital that is ready, and options that all look like sales pitches.", [
        ("Land acquisition", "Sourced to your brief, read layer by layer before you commit.", "/services/land-acquisition/"),
        ("Income assets", "Pre-leased offices, retail and warehouses, read for the buyer.", "/services/income-assets/"),
        ("Residential investment", "Projects and resale judged from the buyer's side only.", "/services/residential-investment/"),
    ]),
    ("Families and NRIs", "Holdings across generations and borders, brought to one plan.", [
        ("Family land", "Inherited and multi-heir land on one map and one plan.", "/services/family-land/"),
        ("NRI land counsel", "Land in India, handled for families who live abroad.", "/services/nri-land/"),
        ("Holdings review", "Every property read as one portfolio: hold, design or sell.", "/engage/"),
    ]),
    ("Businesses", "A factory, a warehouse or an office: where, and on what terms.", [
        ("Business sites", "Location, lease or own, and terms for the occupier.", "/services/business-sites/"),
        ("Land acquisition", "Industrial and commercial land, with its paper read first.", "/services/land-acquisition/"),
        ("Sale mandates", "Surplus land and buildings sold properly.", "/services/sale-mandates/"),
    ]),
]

FEES_M = [
    ("Growth audit", "Free", "A written read of how your brand is found, seen and chosen today."),
    ("Projects", "Fixed fee", "Strategy, identity and websites. Quoted and agreed in writing first."),
    ("Retainers", "Monthly", "Search, ads and content, reviewed monthly. No long lock-in."),
    ("Media spend", "Yours, direct", "Paid from your account to Google or Meta. Never marked up."),
]

PRINCIPLES = [
    ("1", "payer", "Only the client we act for. Never both sides, never a developer we are asked to judge."),
    ("0", "markups", "Fees in writing before work begins. Media spend goes straight from you to the platform."),
    ("100", "% yours", "Domains, ad accounts, data, designs and files stay in your name, always."),
]


def c_doors():
    re_chips = "".join(f'<li style="--c:{i}">{n}</li>' for i, n in enumerate(["Landowner advisory", "Acquisition", "Permission", "Sale mandates", "Income assets", "Business sites"]))
    gr_chips = "".join(f'<li style="--c:{i}">{g[1]}</li>' for i, g in enumerate(GROWTH))
    return ('<div class="doors">'
            '<a class="door rv" href="#real-estate"><span class="door-n">I</span>'
            '<span class="door-t">Real estate <em>advisory</em></span>'
            '<span class="door-l">For those who hold land, buy it, sell it, or need a site.</span>'
            f'<ul class="chips">{re_chips}</ul><span class="door-go">Enter →</span></a>'
            '<a class="door rv" href="#brand-growth"><span class="door-n">II</span>'
            '<span class="door-t">Brand <em>&amp;</em> Growth</span>'
            '<span class="door-l">For companies that want to be trusted, found and chosen.</span>'
            f'<ul class="chips">{gr_chips}</ul><span class="door-go">Enter →</span></a>'
            '</div>')


def c_reaud():
    tabs, panels = [], []
    for i, (lab, line, items) in enumerate(REAUD):
        sel = "true" if i == 0 else "false"
        tabs.append(f'<button class="tab" role="tab" id="aud-t{i}" aria-controls="aud-p{i}" aria-selected="{sel}" tabindex="{0 if i == 0 else -1}">{lab}</button>')
        rows = "".join(f'<a class="row" href="{u}" style="--i:{k}"><span class="row-n">{k + 1:02d}</span>'
                       f'<span class="row-t">{n}</span><span class="row-l">{l}</span><span class="row-go">→</span></a>'
                       for k, (n, l, u) in enumerate(items))
        panels.append(f'<div class="panel" role="tabpanel" id="aud-p{i}" aria-labelledby="aud-t{i}"{"" if i == 0 else " hidden"}>'
                      f'<p class="panel-l">{line}</p><div class="rows">{rows}</div></div>')
    return f'<div class="aud rv" data-tabs><div class="tabs" role="tablist" aria-label="Who we advise">{"".join(tabs)}</div>{"".join(panels)}</div>'


def c_method3():
    steps = [("Access", "What reaches the land.", "Priced value"), ("Permission", "What the land may become.", "Negotiated value"),
             ("Purpose", "What the land actually becomes.", "Designed value")]
    cols = "".join(f'<div class="m3-s" style="--i:{i}"><span class="m3-dot"></span><p class="m3-k">{k}</p>'
                   f'<p class="m3-t">{t}</p><p class="m3-l">{l}</p></div>' for i, (t, l, k) in enumerate(steps))
    return f'<div class="m3 rv"><div class="m3-line"><span></span></div>{cols}</div>'


def c_growth():
    n = len(GROWTH) - 1
    nodes, cards = [], []
    for i, (s, name, line, ic) in enumerate(GROWTH[:n]):
        nodes.append(f'<button class="fw-node" type="button" style="--a:{i * 360 / n}deg" data-i="{i}" '
                     f'aria-label="{html.escape(name)}">{icon(ic)}<span>{name}</span></button>')
    for i, (s, name, line, ic) in enumerate(GROWTH):
        cards.append(f'<a class="gcard rv" href="/marketing/{s}/" style="--i:{i % 3}" data-i="{i}">{icon(ic)}'
                     f'<span class="gcard-t">{name}</span><span class="gcard-l">{line}</span><span class="gcard-go">→</span></a>')
    lines = "".join(f'<p class="fw-say" data-say="{i}"{"" if i == 0 else " hidden"}><b>{g[1]}</b>{g[2]}</p>' for i, g in enumerate(GROWTH[:n]))
    return ('<div class="growth">'
            f'<div class="fw rv" data-fw aria-label="The growth system"><div class="fw-ring"></div>{"".join(nodes)}'
            f'<div class="fw-core"><p class="fw-k">One system</p>{lines}</div></div>'
            f'<div class="gcards">{"".join(cards)}</div></div>')


def c_principles():
    items = "".join(f'<div class="pr rv" style="--i:{i}"><p class="pr-n"><span data-count="{n}">{n}</span><small>{u}</small></p><p class="pr-l">{l}</p></div>'
                    for i, (n, u, l) in enumerate(PRINCIPLES))
    return f'<div class="prs">{items}</div>'


def c_feetabs():
    def cells(rows):
        return "".join(f'<div class="fee"><p class="fee-n">{n}</p><p class="fee-fig">{f}</p><p class="fee-l">{t}</p></div>' for n, f, t in rows)
    return ('<div class="ftabs rv" data-tabs><div class="tabs" role="tablist" aria-label="Fees by practice">'
            '<button class="tab" role="tab" id="fee-t0" aria-controls="fee-p0" aria-selected="true" tabindex="0">Real estate</button>'
            '<button class="tab" role="tab" id="fee-t1" aria-controls="fee-p1" aria-selected="false" tabindex="-1">Brand &amp; Growth</button></div>'
            f'<div class="panel" role="tabpanel" id="fee-p0" aria-labelledby="fee-t0"><div class="fees">{cells(FEES)}</div></div>'
            f'<div class="panel" role="tabpanel" id="fee-p1" aria-labelledby="fee-t1" hidden><div class="fees">{cells(FEES_M)}</div></div></div>')


def c_mfees():
    cells = "".join(f'<div class="fee"><p class="fee-n">{n}</p><p class="fee-fig">{f}</p><p class="fee-l">{t}</p></div>' for n, f, t in FEES_M)
    return f'<div class="fees rv">{cells}</div>'


def c_fees():
    cells = "".join(f'<div class="fee"><p class="fee-n">{n}</p><p class="fee-fig">{f}</p><p class="fee-l">{t}</p></div>' for n, f, t in FEES)
    return f'<div class="fees rv">{cells}</div>'


def c_chipsregions():
    items = "".join(f'<a href="{u}">{n}</a>' for n, u in STRIP)
    return f'<div class="rchips rv">{items}</div>'


def c_principal2():
    return ('<div class="pp rv"><figure class="pp-img"><img src="/assets/arjun-dixit.webp" alt="Arjun Dixit, Principal of Advait, New Delhi" '
            'width="640" height="640" loading="lazy" decoding="async"></figure><div class="pp-txt">'
            '<p class="pp-q">I started in real estate in 2021, and built a product brand of my own before advising anyone on theirs. '
            'Both taught me the same thing: an asset is worth what someone builds into it.</p>'
            '<p class="pp-s">Arjun Dixit <span>Principal · New Delhi</span></p>'
            '<div class="btns pp-b"><a class="btn btn-line btn-sm" href="/approach/">How I work →</a></div></div></div>')


def c_audit():
    return ('<form class="mform rv" data-mform novalidate>'
            '<div class="mform-grid">'
            '<label><span>Your name</span><input name="name" autocomplete="name" required></label>'
            '<label><span>Company or brand</span><input name="brand" autocomplete="organization" required></label>'
            '<label class="wide"><span>Website, or one product link</span><input name="product" required></label>'
            '<label><span>WhatsApp number</span><input name="phone" type="tel" autocomplete="tel" inputmode="tel" required></label>'
            '<label><span>What you need most</span><select name="channel"><option>To be found on Google and AI search</option>'
            '<option>A website that converts</option><option>A stronger brand</option><option>Ads that return revenue</option>'
            '<option>Not sure yet</option></select></label>'
            '</div><div class="btns"><button class="btn btn-solid" type="submit">Request the free audit →</button></div>'
            '<p class="small" data-status role="status">We reply on WhatsApp. Your details are used for this audit only.</p></form>')


MKT = [(g[0], g[1], g[2]) for g in GROWTH]


RE_ICONS = {
    "landowner-advisory": '<path d="M3 18.5c3-4 6-6 9-6s6 2 9 6M3 14c2.5-3 5-4.5 7.5-4.5M12 9.5l2-5 2 5"/>',
    "land-acquisition": '<circle cx="8" cy="12" r="4"/><path d="M12 12h9M18 12v3M15 12v2"/>',
    "permission": '<path d="M6 3.5h9l3.5 3.5v13.5H6z"/><path d="M15 3.5V7h3.5M9 12l2 2 4-4M9 17h6"/>',
    "value-design": '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
    "family-land": '<circle cx="12" cy="8" r="4.5"/><path d="M12 12.5v8M8 20.5h8M12 16l-3-2M12 17l3-2"/>',
    "nri-land": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.8 3 2.8 15 0 18M12 3c-2.8 3-2.8 15 0 18"/>',
    "sale-mandates": '<path d="M3.5 12.5V4h8.5l8.5 8.5-8.5 8.5z"/><circle cx="8" cy="8.5" r="1.5"/>',
    "income-assets": '<path d="M5 20.5V5h9v15.5M14 9.5h5v11M3 20.5h18M8 8.5h3M8 12h3M8 15.5h3"/>',
    "residential-investment": '<path d="M7 20.5V6.5L12 3l5 3.5v14M4 20.5h16M10 9h.01M14 9h.01M10 12.5h.01M14 12.5h.01M10 16h.01M14 16h.01"/>',
    "business-sites": '<path d="M3.5 20.5V10l5 3V10l5 3V6.5h3v14M3.5 20.5h17M19.5 20.5V12"/>',
}


def svg_icon(paths, cls="ico"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


def c_switch():
    """Two practices behind two tabs. A tab opens its own services as an exploded view; the other stays shut."""
    practices = [
        ("re", "I", "Real estate", "advisory", f"{len(SERVICES)} services",
         "For those who hold land, buy it, sell it, or need a site.",
         "Access · Permission · Purpose", "Paid only by the client we act for.",
         [(f"/services/{sl}/", n, l, svg_icon(RE_ICONS[sl])) for sl, n, l in SERVICES],
         [("See the practice →", "/services/", "solid"), ("Start a conversation", "/engage/", "line")]),
        ("mk", "II", "Brand", "&amp; Growth", f"{len(GROWTH)} services",
         "For companies that want to be trusted, found and chosen.",
         "Audit · Position · Build · Launch · Compound", "You own every account, file and design.",
         [(f"/marketing/{sl}/", n, l, icon(ic)) for sl, n, l, ic in GROWTH],
         [("See the practice →", "/marketing/", "solid"), ("Free growth audit", MK_READ, "line")]),
    ]
    tabs, panels = [], []
    for i, (k, num, t1, t2, count, aud, steps, promise, items, ctas) in enumerate(practices):
        on = i == 0
        tabs.append(f'<button class="px-tab" type="button" role="tab" id="pxt-{k}" aria-controls="pxp-{k}" '
                    f'aria-selected="{"true" if on else "false"}" tabindex="{0 if on else -1}" data-k="{k}">'
                    f'<span class="px-tn">{num}</span><span class="px-tt">{t1} <em>{t2}</em></span>'
                    f'<span class="px-ts">{count}</span></button>')
        cards = "".join(
            f'<a class="px-c" href="{u}" style="--n:{j}" data-n="{j}">{ic}<span class="px-cn">{j + 1:02d}</span>'
            f'<span class="px-ct">{n}</span><span class="px-cl">{l}</span><span class="px-go">→</span></a>'
            for j, (u, n, l, ic) in enumerate(items))
        btn = " ".join(f'<a class="btn btn-{st} btn-sm" href="{u}">{lb}</a>' for lb, u, st in ctas)
        hub = (f'<div class="px-hub"><span class="px-hn">{num}</span><p class="px-ht">{t1} <em>{t2}</em></p>'
               f'<p class="px-ha">{aud}</p><p class="px-hs">{steps}</p><p class="px-hp">{promise}</p>'
               f'<div class="px-hb">{btn}</div></div>')
        panels.append(f'<div class="px-p" role="tabpanel" id="pxp-{k}" aria-labelledby="pxt-{k}" data-k="{k}"'
                      f'{"" if on else " hidden"}><svg class="px-lines" aria-hidden="true"></svg>'
                      f'<div class="px-grid px-g{len(items)}">{hub}{cards}</div></div>')
    return (f'<div class="px" data-px><div class="px-tabs" role="tablist" aria-label="Choose a practice">'
            f'<span class="px-ind" aria-hidden="true"></span>{"".join(tabs)}</div>'
            f'<div class="px-stage">{"".join(panels)}</div></div>')


# ---------- v6: practice-aware home. The chosen practice sets the mode of every section below. ----------

def jv(k, inner, cls=""):
    return f'<div class="jv{(" " + cls) if cls else ""}" data-k="{k}">{inner}</div>'


SVG_TABLE = '''<svg class="g-table" viewBox="0 0 520 380" role="img" aria-label="A broker paid by the other side, and Advait seated on your side only">
<defs><path id="gt-fee" d="M430 200 C 400 120, 330 70, 262 70"/><radialGradient id="gt-glow"><stop offset="0" stop-color="var(--forest)" stop-opacity=".55"/><stop offset="1" stop-color="var(--forest)" stop-opacity="0"/></radialGradient></defs>
<rect class="g-draw" x="150" y="140" width="220" height="120" rx="14"/>
<path class="g-draw g-faint" d="M150 200 H370"/>
<circle class="g-draw" cx="430" cy="200" r="26"/><text x="430" y="252" class="g-t">The other side</text>
<circle class="g-draw" cx="262" cy="70" r="22"/><text x="262" y="30" class="g-t">Broker</text>
<path class="g-draw g-dash" d="M430 200 C 400 120, 330 70, 262 70"/>
<circle class="g-coin" r="5"><animateMotion dur="2.6s" repeatCount="indefinite" rotate="auto"><mpath href="#gt-fee"/></animateMotion></circle>
<circle class="g-coin" r="5"><animateMotion dur="2.6s" begin="1.3s" repeatCount="indefinite"><mpath href="#gt-fee"/></animateMotion></circle>
<text x="372" y="112" class="g-t g-s">commission</text>
<circle cx="90" cy="200" r="70" fill="url(#gt-glow)" class="g-pulse"/>
<circle class="g-draw" cx="90" cy="200" r="26"/><text x="90" y="252" class="g-t">You</text>
<circle class="g-ring" cx="90" cy="200" r="40"/>
<text x="90" y="300" class="g-t g-gold">Advait sits here</text>
<path class="g-draw g-gold-s" d="M60 316 H120"/>
</svg>'''

SVG_FUNNEL = '''<svg class="g-funnel" viewBox="0 0 520 380" role="img" aria-label="Ad spend leaking out of a brand that is not found, trusted or chosen">
<path class="g-draw" d="M110 60 H410 L350 160 H170 Z"/>
<path class="g-draw" d="M170 172 H350 L310 250 H210 Z"/>
<path class="g-draw" d="M210 262 H310 L285 320 H235 Z"/>
<text x="260" y="118" class="g-t">Found</text><text x="260" y="216" class="g-t">Trusted</text><text x="260" y="296" class="g-t">Chosen</text>
<g class="g-leak"><circle cx="150" cy="128" r="4"/><circle cx="196" cy="226" r="4"/><circle cx="228" cy="306" r="4"/></g>
<g class="g-leak g-leak2"><circle cx="150" cy="128" r="3"/><circle cx="196" cy="226" r="3"/><circle cx="228" cy="306" r="3"/></g>
<text x="34" y="150" class="g-t g-s g-l">not found</text><text x="70" y="250" class="g-t g-s g-l">not trusted</text><text x="120" y="334" class="g-t g-s g-l">not chosen</text>
<g class="g-drop"><circle cx="200" cy="30" r="5"/><circle cx="260" cy="20" r="5"/><circle cx="320" cy="30" r="5"/></g>
<text x="260" y="14" class="g-t g-s">ad spend</text>
<path class="g-draw g-gold-s" d="M260 330 V362"/><text x="260" y="378" class="g-t g-gold">sales</text>
</svg>'''

PAIN = {
    "re": ("The problem", "Most advice on land is paid by <em>the other side.</em>",
           "A broker usually earns when the deal closes, and often from the buyer or the developer. The advice bends toward the close. We take one fee, from one client, so we can say no.",
           [("1", "client pays us"), ("0", "commission from the other side")], SVG_TABLE),
    "mk": ("The problem", "Spend that is not built on a brand <em>leaks.</em>",
           "Ads buy attention. If people cannot find you, do not trust what they find, or see no reason to choose you, the money runs out of the funnel. We fix the funnel before we fill it.",
           [("0", "markup on your media spend"), ("100%", "of accounts in your name")], SVG_FUNNEL),
}

STEPS = {
    "re": [("Ground Session", "60 to 75 minutes on your land, your paper and your options. ₹15,000, credited in full.", "M4 12h16M12 4v16"),
           ("Written mandate", "Who pays us, what we do and what we will not do. Signed before work begins.", "M6 3.5h9l3.5 3.5v13.5H6zM9 12l2 2 4-4"),
           ("Read the land", "Title, permission, market and the plan the corridor allows, read layer by layer.", "M3 18c3-4 6-6 9-6s6 2 9 6M3 13.5c2.5-3 5-4.5 7.5-4.5"),
           ("Act for you", "We negotiate, sell or buy on your side of the table, and only yours.", "M4 12h12M12 6l6 6-6 6"),
           ("Close and hand over", "Paper in order, money where it should be, and the next step written down.", "M5 12l4 4 10-10")],
    "mk": [("Audit", "How you are found, seen and chosen today, against your competitors. Free.", "M10.5 4.5a6 6 0 1 0 0 12a6 6 0 1 0 0-12zM15 15l5.5 5.5"),
           ("Position", "The promise only you can make, and the buyer it is for.", "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8z"),
           ("Build", "Identity, website and content, built on that promise.", "M3.5 3.5h7v7h-7zM13.5 13.5h7v7h-7zM13.5 3.5h7v7h-7z"),
           ("Launch", "Search, AI visibility and paid media, measured by revenue.", "M5 19L19 5M10 5h9v9"),
           ("Compound", "Monthly reviews. What works gets more; what does not is cut.", "M3.5 20.5h17M6 17v-4M10 17v-7M14 17v-5M18 17V6")],
}

def m_doc():
    return ('<div class="mk-paper mp1"><p class="mp-k">Land Value Brief</p><p class="mp-h">Parcel read, layer by layer</p>'
            '<svg viewBox="0 0 220 120" class="mp-map" aria-hidden="true">'
            + "".join(f'<path class="g-draw g-faint" d="M{-10+i*6} {120-i*9} C 60 {90-i*10}, 140 {130-i*14}, 240 {70-i*8}"/>' for i in range(9))
            + '<path class="mp-parcel" d="M84 40 L150 34 L166 78 L98 92 Z"/><circle cx="125" cy="62" r="3" class="g-coin"/></svg>'
            '<div class="mp-lines"><i style="--w:92%"></i><i style="--w:78%"></i><i style="--w:64%"></i></div>'
            '<p class="mp-tag">Title · Permission · Market · Plan</p></div>')

def m_options():
    rows = [("Joint development", 62, ""), ("Sale now", 44, ""), ("Hold and design", 86, " on")]
    return ('<div class="mk-paper mp2"><p class="mp-k">Options, side by side</p><p class="mp-h">Weighed for the owner alone</p>'
            + "".join(f'<div class="mp-row{c}"><span>{n}</span><b style="--v:{v}%"></b></div>' for n, v, c in rows)
            + '<p class="mp-tag">Illustration</p></div>')

def m_mandate():
    return ('<div class="mk-paper mp3"><p class="mp-k">Mandate</p><p class="mp-h">One client. One fee. In writing.</p>'
            '<div class="mp-lines"><i style="--w:96%"></i><i style="--w:88%"></i><i style="--w:72%"></i><i style="--w:80%"></i></div>'
            '<p class="mp-fee">Fee · agreed before work begins</p>'
            '<svg viewBox="0 0 200 50" class="mp-sig" aria-hidden="true"><path class="g-draw g-gold-s" d="M8 36 C 30 6, 44 46, 62 22 S 92 10, 104 30 S 140 40, 150 18 S 180 26, 192 20"/></svg></div>')

def m_brand():
    sw = "".join(f'<i style="background:{c}"></i>' for c in ("#14110C", "#E2B05A", "#EFE9DF", "#1F3A2E"))
    return ('<div class="mk-paper mp1"><p class="mp-k">Brand system</p><p class="mp-h">A look and a voice the whole company can use</p>'
            f'<div class="mp-sw">{sw}</div><div class="mp-type"><span class="mp-aa">Aa</span><span class="mp-aa2">Aa</span>'
            '<svg viewBox="0 0 60 60" class="mp-logo" aria-hidden="true"><circle class="g-draw" cx="30" cy="30" r="24"/><path class="g-draw g-gold-s" d="M18 40 L30 16 L42 40 M23 31 H37"/></svg></div>'
            '<p class="mp-tag">Identity · Type · Colour · Voice</p></div>')

def m_site():
    return ('<div class="mk-paper mp2 mp-browser"><div class="mp-bar"><i></i><i></i><i></i><span>yourbrand.in</span></div>'
            '<div class="mp-hero"><i style="--w:70%"></i><i style="--w:46%"></i><b>Buy now</b></div>'
            '<div class="mp-grid"><i></i><i></i><i></i></div><p class="mp-tag">Websites built to convert</p></div>')

def m_ai():
    return ('<div class="mk-paper mp3 mp-ai"><p class="mp-q">Who makes the sturdiest steel bottles in India?</p>'
            '<div class="mp-a"><i style="--w:94%"></i><i style="--w:80%"></i><span class="mp-cite">Your brand · cited</span><i style="--w:66%"></i></div>'
            '<div class="mp-serp"><span>yourbrand.in</span><i style="--w:84%"></i><i style="--w:58%"></i></div>'
            '<p class="mp-tag">Illustration · found on Google, cited by AI</p></div>')

HOLD = {
    "re": ("What you hold", "Paper you can act on, <em>not a pitch.</em>", [m_doc(), m_options(), m_mandate()]),
    "mk": ("What you get", "A brand people find, trust <em>and choose.</em>", [m_brand(), m_site(), m_ai()]),
}

FINAL = {
    "re": ("Start here", "Bring the land. <em>Leave with a plan.</em>",
           "A Ground Session reads your land, your paper and your options in 60 to 75 minutes. ₹15,000, credited in full against any mandate.",
           [("Start a conversation →", "/engage/", "solid"), ("See every service", "/services/", "line")]),
    "mk": ("Start here", "See how your brand is <em>found, seen and chosen.</em>",
           "Send your website or one product. We return a written read of where you stand today, and what we would change first. Free, with no obligation.",
           [("See the practice", "/marketing/", "line")]),
}


def c_journey():
    out = ['<div class="env" aria-hidden="true"><i class="env-c"></i><i class="env-g"></i></div>']
    # problem
    pain = []
    for k, (eb, h, p, stats, svg) in PAIN.items():
        st = "".join(f'<div class="pn-s"><b><span data-count="{n.rstrip("%")}">{n.rstrip("%")}</span>{"%" if n.endswith("%") else ""}</b><span>{t}</span></div>' for n, t in stats)
        pain.append(jv(k, f'<div class="pn"><div class="pn-txt"><p class="eyebrow rv">{eb}</p><h2 class="rv">{h}</h2>'
                          f'<p class="pn-p rv">{p}</p><div class="pn-st rv">{st}</div></div>'
                          f'<div class="pn-fig rv">{svg}</div></div>'))
    out.append(f'<section class="sec jsec" id="the-problem"><div class="wrap">{"".join(pain)}</div></section>')
    # method, pinned horizontal on wide screens
    mt = []
    for k, steps in STEPS.items():
        cards = "".join(
            f'<li class="mt-c"><span class="mt-n">{i + 1:02d}</span>'
            f'<svg class="mt-i" viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg>'
            f'<h3>{n}</h3><p>{l}</p></li>' for i, (n, l, d) in enumerate(steps))
        title = "From first call to <em>closing.</em>" if k == "re" else "From audit to <em>compounding.</em>"
        mt.append(jv(k, f'<div class="mt" style="--steps:{len(steps)}"><div class="mt-pin"><div class="wrap mt-head">'
                        f'<p class="eyebrow">How it runs</p><h2>{title}</h2><div class="mt-bar"><i></i></div></div>'
                        f'<ol class="mt-track">{cards}</ol></div></div>'))
    out.append(f'<section class="sec jsec mt-sec" id="how-it-runs">{"".join(mt)}</section>')
    # what you hold
    hold = []
    for k, (eb, h, papers) in HOLD.items():
        hold.append(jv(k, f'<p class="eyebrow rv">{eb}</p><h2 class="rv">{h}</h2>'
                          f'<div class="papers">{"".join(f"""<div class="pw rv" style="--i:{i}">{x}</div>""" for i, x in enumerate(papers))}</div>'))
    out.append(f'<section class="sec jsec" id="what-you-hold"><div class="wrap">{"".join(hold)}</div></section>')
    # close the section this sits in, and open an empty one for the renderer to close
    return "</div></section>" + "".join(out) + '<section class="sec-void" hidden><div>'


def c_closing():
    fin = []
    for k, (eb, h, p, ctas) in FINAL.items():
        btn = " ".join(f'<a class="btn btn-{st}" href="{u}">{lb}</a>' for lb, u, st in ctas)
        extra = c_audit() if k == "mk" else ('<div class="rchips">' + "".join(
            f'<a href="/regions/{s}/">{n}</a>' for s, n in REGIONS) + '</div>')
        fin.append(jv(k, f'<div class="fin"><div class="fin-txt"><p class="eyebrow rv">{eb}</p><h2 class="rv">{h}</h2>'
                         f'<p class="fin-p rv">{p}</p><div class="btns rv">{btn}</div></div><div class="fin-act rv">{extra}</div></div>'))
    return ('</div></section><section class="sec jsec" id="begin"><div class="wrap">' + "".join(fin)
            + '</div></section><section class="sec-void" hidden><div>')


def c_feemode():
    def cells(rows):
        return "".join(f'<div class="fee rv" style="--i:{i}"><p class="fee-n">{n}</p><p class="fee-fig">{f}</p><p class="fee-l">{t}</p></div>'
                       for i, (n, f, t) in enumerate(rows))
    return jv("re", f'<div class="fees">{cells(FEES)}</div>') + jv("mk", f'<div class="fees">{cells(FEES_M)}</div>')


def c_proofmode():
    rows = {"re": [("1", "payer", "Only the client we act for. Never both sides, never a developer we are asked to judge."),
                   ("100", "% credited", "The Ground Session fee, credited in full against any mandate that follows."),
                   (str(len(REGIONS)), "regions", "Delhi NCR, Haryana, western UP, the Tricity and Himachal, read on the ground.")],
            "mk": [("0", "markups", "Media spend goes straight from your account to Google or Meta."),
                   ("100", "% yours", "Domains, ad accounts, data, designs and files stay in your name."),
                   ("7", "disciplines", "Strategy to search to ads, run as one system with one owner.")]}
    out = []
    for k, items in rows.items():
        cells = "".join(f'<div class="pr rv" style="--i:{i}"><p class="pr-n"><span data-count="{n}">{n}</span><small>{u}</small></p><p class="pr-l">{l}</p></div>'
                        for i, (n, u, l) in enumerate(items))
        out.append(jv(k, f'<div class="prs">{cells}</div>'))
    return "".join(out)


# ---------- v7: the practice pages carry the home page's treatment ----------

def stack_art(k):
    if k == "re":
        layers = [("Plan", "grid"), ("Market", "bars"), ("Permission", "stamp"), ("Title", "lines")]
        cap = "A parcel, read layer by layer"
    else:
        layers = [("Revenue", "bars"), ("Search and ads", "lines"), ("Website", "grid"), ("Brand", "stamp")]
        cap = "One system, built from the brand up"
    plates = []
    for i, (lab, tex) in enumerate(layers):
        y = 84 + i * 82
        off = (3 - i) * 62
        r = f"M210 {y - 44} L340 {y} L210 {y + 44} L80 {y} Z"
        if tex == "lines":
            t = "".join(f'<path d="M{130 + j * 22} {y - 12 + j * 7.5} l40 14"/>' for j in range(5))
        elif tex == "grid":
            t = (f'<path d="M145 {y - 22} L275 {y + 22} M175 {y - 32} L305 {y + 12} M115 {y - 12} L245 {y + 32}'
                 f' M245 {y - 32} L115 {y + 12} M275 {y - 22} L145 {y + 22} M305 {y - 12} L175 {y + 32}"/>')
        elif tex == "bars":
            t = "".join(f'<path d="M{150 + j * 30} {y + 14 - j * 4} v-{10 + j * 9}"/>' for j in range(5))
        else:
            t = f'<ellipse cx="210" cy="{y}" rx="34" ry="12"/><ellipse cx="210" cy="{y}" rx="18" ry="6"/>'
        plates.append(
            f'<g class="st-p" style="--off:{off}px;--i:{i}"><path class="st-face" d="{r}"/>'
            f'<path class="st-edge" d="M80 {y} v10 L210 {y + 54} L340 {y + 10} v-10"/><g class="st-tex">{t}</g>'
            f'<path class="st-lead" d="M340 {y} H392"/><text x="398" y="{y + 5}" class="st-l">{lab}</text></g>')
    return (f'<figure class="hero-art rv"><svg viewBox="0 0 480 420" class="st" role="img" aria-label="{cap}">'
            f'{"".join(reversed(plates))}</svg><figcaption>{cap}</figcaption></figure>')


def standalone(sid, inner, cls="", wrap=True):
    body = f'<div class="wrap">{inner}</div>' if wrap else inner
    return (f'</div></section><section class="sec jsec {cls}" id="{sid}">{body}</section>'
            '<section class="sec-void" hidden><div>')


def px_single(k):
    full = c_switch()
    m = re.search(rf'<div class="px-p" role="tabpanel" id="pxp-{k}".*?</div></div>(?=<div class="px-p"|</div></div>$)', full, re.S)
    panel = m.group(0).replace(" hidden>", ">", 1)
    return f'<div class="px px-single" data-px data-single><div class="px-stage">{panel}</div></div>'


def hub_problem(k):
    eb, h, p, stats, svg = PAIN[k]
    st = "".join(f'<div class="pn-s"><b><span data-count="{n.rstrip("%")}">{n.rstrip("%")}</span>{"%" if n.endswith("%") else ""}</b><span>{t}</span></div>' for n, t in stats)
    return standalone("the-problem", f'<div class="pn"><div class="pn-txt"><p class="eyebrow rv">{eb}</p><h2 class="rv">{h}</h2>'
                                     f'<p class="pn-p rv">{p}</p><div class="pn-st rv">{st}</div></div><div class="pn-fig rv">{svg}</div></div>')


def hub_method(k):
    steps = STEPS[k]
    cards = "".join(f'<li class="mt-c"><span class="mt-n">{i + 1:02d}</span><svg class="mt-i" viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg>'
                    f'<h3>{n}</h3><p>{l}</p></li>' for i, (n, l, d) in enumerate(steps))
    title = "From first call to <em>closing.</em>" if k == "re" else "From audit to <em>compounding.</em>"
    inner = (f'<div class="mt" style="--steps:{len(steps)}"><div class="mt-pin"><div class="wrap mt-head"><p class="eyebrow">How it runs</p>'
             f'<h2>{title}</h2><div class="mt-bar"><i></i></div></div><ol class="mt-track">{cards}</ol></div></div>')
    return standalone("how-it-runs", inner, "mt-sec", wrap=False)


def hub_hold(k):
    eb, h, papers = HOLD[k]
    pw = "".join(f'<div class="pw rv" style="--i:{i}">{x}</div>' for i, x in enumerate(papers))
    return standalone("what-you-hold", f'<p class="eyebrow rv">{eb}</p><h2 class="rv">{h}</h2><div class="papers">{pw}</div>')


def hub_proof(k):
    out = c_proofmode()
    m = re.search(rf'<div class="jv" data-k="{k}">(.*?)</div>(?=<div class="jv"|$)', out, re.S)
    return m.group(1)


def hub_close(k, sid):
    eb, h, p, ctas = FINAL[k]
    btn = " ".join(f'<a class="btn btn-{st}" href="{u}">{lb}</a>' for lb, u, st in ctas if u not in ("/services/", "/marketing/"))
    if k == "re":
        btn = '<a class="btn btn-solid" href="/engage/">Start a conversation →</a> ' + \
              f'<a class="btn btn-line" href="https://wa.me/{WHATSAPP}?text=' + \
              'Hello%20Advait.%20I%20would%20like%20to%20book%20a%20Ground%20Session." rel="noopener">WhatsApp</a>'
        extra = '<div class="rchips">' + "".join(f'<a href="/regions/{s}/">{n}</a>' for s, n in REGIONS) + '</div>'
    else:
        extra = c_audit()
    return standalone(sid, f'<div class="fin"><div class="fin-txt"><p class="eyebrow rv">{eb}</p><h2 class="rv">{h}</h2>'
                           f'<p class="fin-p rv">{p}</p><div class="btns rv">{btn}</div></div><div class="fin-act rv">{extra}</div></div>')

HUB_COMPONENTS = {}
for _k in ("re", "mk"):
    HUB_COMPONENTS[f"{_k}_exploded"] = (lambda k=_k: px_single(k))
    HUB_COMPONENTS[f"{_k}_problem"] = (lambda k=_k: hub_problem(k))
    HUB_COMPONENTS[f"{_k}_method"] = (lambda k=_k: hub_method(k))
    HUB_COMPONENTS[f"{_k}_hold"] = (lambda k=_k: hub_hold(k))
    HUB_COMPONENTS[f"{_k}_proof"] = (lambda k=_k: hub_proof(k))
HUB_COMPONENTS["re_close"] = lambda: hub_close("re", "begin")
HUB_COMPONENTS["mk_close"] = lambda: hub_close("mk", "growth-audit")


COMPONENTS = {"switch": c_switch, "journey": c_journey, "closing": c_closing, "feemode": c_feemode, "proofmode": c_proofmode, "fees": c_fees, "regions": c_regions, "principal": c_principal, "study": c_study,
              "services": c_services, "regionlist": c_regionlist, "atlas": c_atlas, "engage": c_engage,
              "mfees": c_mfees, "bothfees": c_bothfees, "mservices": c_mservices, "principalm": c_principal_m,
              "practices": c_practices, "chain": c_chain, "mform": c_mform, "mcta": c_mcta,
              "catre": lambda: c_catalogue("re"), "catmk": lambda: c_catalogue("mk"),
              "doors": c_doors, "reaud": c_reaud, "method3": c_method3, "growth": c_growth,
              "principles": c_principles, "feetabs": c_feetabs, "rchips": c_chipsregions,
              "principal2": c_principal2, "audit": c_audit}
COMPONENTS.update(HUB_COMPONENTS)


# ---------- body markup ----------

def render(body, page):
    out, para = [], []
    state = {"open": False, "km": 0}
    lines = body.split("\n")
    i = 0

    def flush():
        if para:
            out.append(f'<p class="rv">{inline(" ".join(para), page)}</p>')
            para.clear()

    def block(prefix_test):
        nonlocal i
        got = []
        while i < len(lines) and prefix_test(lines[i]):
            got.append(lines[i].rstrip())
            i += 1
        return got

    def until_end():
        nonlocal i
        got = []
        while i < len(lines) and lines[i].strip() != "!end":
            got.append(lines[i].rstrip())
            i += 1
        i += 1
        return [g for g in got if g.strip()]

    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            flush(); i += 1; continue
        if ln.startswith("## "):
            flush()
            if state["open"]:
                out.append("</div></section>")
            m = re.match(r"## (.+?)(?:\s*\{(.+)\})?$", ln)
            title, marker = m.group(1), m.group(2)
            if marker and marker.startswith(("KM ", "Nº")):
                km = marker
            elif page.startswith("/marketing/"):
                state["km"] += 1
                km = f"Nº {state['km']:02d} · {marker or title}"
            else:
                state["km"] += 18
                km = f"KM {state['km']:03d} · {marker or title}"
            sid = slug(title)
            cls = "sec"
            if "[circle]" in title:
                title = title.replace("[circle]", "").strip(); cls += " sec-circle"
            if "[ink]" in title:
                title = title.replace("[ink]", "").strip(); cls += " sec-ink"
            if "[practice]" in title:
                title = title.replace("[practice]", "").strip(); cls += " sec-practice"
            sid_override = None
            mm = re.search(r"\s*#([a-z0-9-]+)$", title)
            if mm:
                sid_override = mm.group(1); title = title[:mm.start()].strip()
            out.append(f'<section class="{cls}" id="{sid_override or slug(title)}"><div class="wrap">'
                       f'<h2 class="rv">{inline(title, page)}</h2>')
            state["open"] = True
            i += 1; continue
        if ln.startswith("### "):
            flush()
            t = ln[4:]
            out.append(f'<h3 class="rv" id="{slug(t)}">{inline(t, page)}</h3>')
            i += 1; continue
        if ln.startswith("- "):
            flush()
            items = block(lambda l: l.startswith("- "))
            out.append('<ul class="rv">' + "".join(f"<li>{inline(x[2:], page)}</li>" for x in items) + "</ul>")
            continue
        if re.match(r"\d+\. ", ln):
            flush()
            items = block(lambda l: bool(re.match(r"\d+\. ", l)))
            out.append('<ol class="rv">' + "".join(f"<li>{inline(re.sub(r'^\d+\. ', '', x), page)}</li>" for x in items) + "</ol>")
            continue
        if ln.startswith("> "):
            flush()
            items = block(lambda l: l.startswith("> "))
            out.append('<blockquote class="pull rv"><p>' + inline(" ".join(x[2:] for x in items), page) + "</p></blockquote>")
            continue
        if ln.startswith("|"):
            flush()
            rows = [r for r in block(lambda l: l.startswith("|")) if not re.match(r"^\|[\s:|-]+\|$", r)]
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            head = "".join(f'<th scope="col">{inline(c, page)}</th>' for c in cells[0])
            body_rows = "".join("<tr>" + "".join(
                (f'<th scope="row">{inline(c, page)}</th>' if j == 0 else f"<td>{inline(c, page)}</td>")
                for j, c in enumerate(r)) + "</tr>" for r in cells[1:])
            out.append(f'<div class="tbl rv"><table><thead><tr>{head}</tr></thead><tbody>{body_rows}</tbody></table></div>')
            continue
        if ln.startswith("<"):
            flush()
            out.append("\n".join(block(lambda l: l.strip() != "")))
            continue
        if ln.startswith("!"):
            flush()
            m = re.match(r"!(/?[\w]+)\s*(.*)$", ln)
            name, arg = m.group(1), m.group(2).strip()
            i += 1
            if name == "div":
                out.append(f'<div class="{arg} rv">')
            elif name == "/div":
                out.append("</div>")
            elif name == "cells":
                items = until_end()
                out.append(f'<div class="cells c{arg or 3} rv">' + "".join(
                    f'<p class="cell">{inline(x[2:], page)}</p>' for x in items) + "</div>")
            elif name == "cards":
                items = until_end()
                html_items = []
                for x in items:
                    parts = [p.strip() for p in x[2:].split("::")]
                    t, d = parts[0], parts[1]
                    flag = parts[2] if len(parts) > 2 else ""
                    sub = parts[3] if len(parts) > 3 else ""
                    hl = " hl" if "hl" in flag.split() else ""
                    url = next((f for f in flag.split() if f.startswith("/")), "")
                    tag = "a" if url else "div"
                    href = f' href="{url}"' if url else ""
                    subp = f'<p class="mono">{inline(sub, page)}</p>' if sub else ""
                    more = '<span class="arrow">Read →</span>' if url else ""
                    html_items.append(f'<{tag} class="card{hl}"{href}>{subp}<h3>{inline(t, page)}</h3><p>{inline(d, page)}</p>{more}</{tag}>')
                out.append(f'<div class="cells c{arg or 3} rv">' + "".join(html_items) + "</div>")
            elif name == "steps":
                items = until_end()
                lis = "".join(f'<li><div><h3>{inline(x[2:].split("::")[0].strip(), page)}</h3><p>{inline(x[2:].split("::")[1].strip(), page)}</p></div></li>' for x in items)
                out.append(f'<ol class="steps rv">{lis}</ol>')
            elif name == "faq":
                items = until_end()
                qa, cur = [], None
                for x in items:
                    if x.startswith("? "):
                        cur = [x[2:], []]; qa.append(cur)
                    else:
                        cur[1].append(x)
                FAQS[page] = [(q, " ".join(a)) for q, a in qa]
                out.append('<div class="faq rv">' + "".join(
                    f'<details><summary>{inline(q, page)}</summary><p>{inline(" ".join(a), page)}</p></details>' for q, a in qa) + "</div>")
            elif name == "links":
                items = until_end()
                lis = []
                for x in items:
                    p = [s.strip() for s in x[2:].split("::")]
                    d = f'<span class="small">{inline(p[2], page)}</span>' if len(p) > 2 else ""
                    lis.append(f'<li><a href="{p[1]}">{inline(p[0], page)}</a>{d}</li>')
                out.append(f'<ul class="index rv" role="list">{"".join(lis)}</ul>')
            elif name == "box":
                items = until_end()
                out.append(f'<aside class="box rv"><p class="mono">{inline(arg, page)}</p>' + "".join(f"<p>{inline(x, page)}</p>" for x in items) + "</aside>")
            elif name == "note":
                out.append(f'<p class="note rv">{inline(arg, page)}</p>')
            elif name == "cta":
                line = f'<p class="cta-line">{inline(arg, page)}</p>' if arg else ""
                out.append(f'<div class="cta-block rv">{line}<div class="btns">{btns(mk=page.startswith("/marketing/"))}</div></div>')
            elif name == "close":
                out.append(f'<div class="cta-block rv"><p class="cta-line">{CLOSE_LINE}</p><div class="btns">{btns()}</div></div>')
            elif name in COMPONENTS:
                out.append(COMPONENTS[name]())
            else:
                sys.exit(f"{page}: unknown directive !{name}")
            continue
        para.append(ln.strip())
        i += 1
    flush()
    if state["open"]:
        out.append("</div></section>")
    return "\n".join(out)


# ---------- page shell ----------

def nav(path, on_video=False):
    items = [("Real estate", "/services/"), ("Brand &amp; Growth", "/marketing/"), ("Approach", "/approach/"),
             ("Insights", "/notes/")]
    lis = "".join(
        f'<li><a href="{u}"{" aria-current=\"page\"" if path.startswith(u) else ""}>{n}</a></li>' for n, u in items)
    if path.startswith("/marketing/"):
        cta_u, cta_l = MK_READ, "Free growth audit"
    else:
        cta_u, cta_l = "/engage/", "Start a conversation"
    return (
        '<a class="skip" href="#main">Skip to content</a>'
        f'<header class="nav{" on-video" if on_video else ""}"><div class="wrap nav-in">'
        '<a class="brand" href="/" aria-label="Advait, home">ADVAIT</a>'
        f'<nav class="nav-menu" id="menu" aria-label="Primary"><ul role="list">{lis}'
        f'<li class="menu-cta"><a href="{cta_u}">{cta_l} →</a></li></ul></nav>'
                f'<a class="btn btn-solid btn-sm nav-cta" href="{cta_u}">{cta_l}</a>'
        '<button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu">Menu</button>'
        "</div></header>")


def footer(path="/"):
    mk = path.startswith("/marketing/")
    svc = "".join(f'<li><a href="/services/{s}/">{n}</a></li>' for s, n, _ in SERVICES)
    msv = "".join(f'<li><a href="/marketing/{s}/">{n}</a></li>' for s, n, _ in MKT)
    reg = "".join(f'<li><a href="/regions/{s}/">{n}</a></li>' for s, n in REGIONS)
    practice = [("Approach", "/approach/"), ("The Circle", "/circle/"), ("Developer Atlas", "/developers/"),
                ("Corridor Desk", "/desk/"), ("Insights", "/notes/"), ("Start a conversation", "/engage/"),
                ("Privacy", "/privacy/"), ("Disclaimer", "/disclaimer/")]
    pr = "".join(f'<li><a href="{u}">{n}</a></li>' for n, u in practice)
    t = MK_WA if mk else "Hello Advait. I would like to speak about land."
    dock_u, dock_l = (MK_READ, "Free growth audit") if mk else ("/engage/", "Start a conversation")
    return (
        '<footer class="foot"><div class="wrap">'
        f'<p class="foot-line">{FOOT_LINE}</p>'
        f'<div class="btns">{btns(mk=mk)}<a class="btn btn-line" href="mailto:{EMAIL}">{EMAIL}</a></div>'
        '<div class="foot-cols">'
        f'<div><p class="mono">Real estate</p><ul role="list"><li><a href="/services/">All real estate services</a></li>{svc}</ul></div>'
        f'<div><p class="mono">Brand &amp; Growth</p><ul role="list"><li><a href="/marketing/">All brand and growth services</a></li>{msv}</ul></div>'
        f'<div><p class="mono">Regions</p><ul role="list"><li><a href="/regions/">All regions</a></li>{reg}</ul></div>'
        f'<div><p class="mono">Practice</p><ul role="list">{pr}</ul></div>'
        "</div>"
        f'<p class="legal">{LEGAL}</p>'
        '<div class="foot-base"><p class="small">© 2026 Advait Consultancy · Arjun Dixit, Principal · New Delhi · By appointment · Paid only by the client</p>'
        "</div>"
        "</div></footer>"
        f'<div class="dock"><a class="btn btn-solid" href="{dock_u}">{dock_l}</a>'
        f'<a class="btn btn-line" href="{wa(t)}" data-wa="{t}">WhatsApp</a></div>')


ORG_ID = SITE + "/#org"


def org():
    return {
        "@type": "ProfessionalService", "@id": ORG_ID, "name": "Advait", "legalName": "Advait Consultancy",
        "alternateName": "Advait Consultancy, New Delhi", "url": SITE + "/", "email": EMAIL,
        "telephone": "+91-96506-50178", "image": OG, "logo": SITE + "/favicon.svg",
        "description": "A private practice in New Delhi with two disciplines: real estate and land advisory across North India, and direct-to-customer marketing for manufacturers. Paid only by the client.",
        "slogan": "Great assets are built, not bought.",
        "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Advait services", "itemListElement": [
            {"@type": "OfferCatalog", "name": "Real estate advisory", "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": n, "url": SITE + "/services/" + s_ + "/"}} for s_, n, _ in SERVICES]},
            {"@type": "OfferCatalog", "name": "Brand and Growth", "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": g[1], "url": SITE + "/marketing/" + g[0] + "/"}} for g in GROWTH]}]},
        "founder": {"@type": "Person", "name": "Arjun Dixit", "jobTitle": "Principal", "image": SITE + "/assets/arjun-dixit.jpg",
                    "worksFor": {"@id": ORG_ID}, "address": {"@type": "PostalAddress", "addressLocality": "New Delhi", "addressCountry": "IN"}},
        "address": {"@type": "PostalAddress", "addressLocality": "New Delhi", "addressRegion": "Delhi", "addressCountry": "IN"},
        "areaServed": [{"@type": "Place", "name": n} for n, _ in STRIP],
        "knowsAbout": ["Land advisory", "Joint development agreements", "Change of land use in Haryana",
                       "Section 80 UP Revenue Code 2006", "Section 118 HP Tenancy and Land Reforms Act",
                       "Agri-tourism and farm stays", "Family land stewardship", "NRI land counsel",
                       "Brand strategy", "Brand identity and design systems", "Website design and development",
                       "Search engine optimisation", "Answer engine optimisation", "Generative engine optimisation",
                       "Performance marketing", "Growth consulting"],
    }


def crumbs_ld(page, crumbs):
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"}]
    for n, (name, url) in enumerate(crumbs, 2):
        items.append({"@type": "ListItem", "position": n, "name": name, "item": SITE + url})
    return {"@type": "BreadcrumbList", "itemListElement": items}


def jsonld(p):
    url = SITE + p["path"]
    crumbs = p["crumbs"] + [(p.get("crumb", p["h1_plain"]), p["path"])]
    kind = p["kind"]
    graph = []
    if kind == "home":
        graph += [org(), {"@type": "WebSite", "@id": SITE + "/#site", "url": SITE + "/", "name": "Advait",
                          "inLanguage": "en-IN", "publisher": {"@id": ORG_ID}}]
    elif kind == "service":
        graph += [{"@type": "Service", "name": p["h1_plain"], "serviceType": p.get("crumb", p["h1_plain"]),
                   "url": url, "description": p["desc"], "provider": {"@id": ORG_ID},
                   "areaServed": [{"@type": "Place", "name": n} for n, _ in STRIP]},
                  crumbs_ld(p, crumbs)]
    elif kind == "mservice":
        graph += [{"@type": "Service", "name": p["h1_plain"], "serviceType": p.get("crumb", p["h1_plain"]),
                   "url": url, "description": p["desc"], "provider": {"@id": ORG_ID},
                   "areaServed": {"@type": "Country", "name": "India"}},
                  crumbs_ld(p, crumbs)]
    elif kind == "atlas":
        graph += [{"@type": "Article", "headline": p["h1_plain"], "description": p["desc"], "url": url,
                   "mainEntityOfPage": url, "datePublished": TODAY, "dateModified": TODAY, "inLanguage": "en-IN",
                   "author": {"@type": "Person", "name": "Arjun Dixit"}, "publisher": {"@id": ORG_ID}, "image": OG},
                  crumbs_ld(p, crumbs)]
    else:
        graph += [{"@type": "WebPage", "name": p["title"], "url": url, "description": p["desc"],
                   "inLanguage": "en-IN", "isPartOf": {"@id": SITE + "/#site"}, "dateModified": p.get("updated", TODAY)}]
        if p["crumbs"] or kind != "page" or p["path"] != "/":
            graph.append(crumbs_ld(p, crumbs))
    if kind != "home":
        graph.append(dict(org(), **{"@type": "ProfessionalService"}))
    if p["path"] in FAQS:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", a).replace("*", "")}}
            for q, a in FAQS[p["path"]]]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))


def asset_v(name):
    return hashlib.sha1((ROOT / "assets" / name).read_bytes()).hexdigest()[:8]


def page_html(p, main):
    url = SITE + p["path"]
    robots = "noindex, follow" if p["kind"] == "404" else "index, follow, max-image-preview:large"
    canon = "" if p["kind"] == "404" else f'<link rel="canonical" href="{url}">'
    og_type = "article" if p["kind"] == "atlas" else "website"
    t, d = html.escape(p["title"]), html.escape(p["desc"])
    fonts = ("https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..800"
             "&family=Hanken+Grotesk:wght@400;500;600&family=Newsreader:ital,opsz,wght@1,6..72,400&family=JetBrains+Mono&display=swap")
    return f"""<!doctype html>
<html lang="en-IN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
{canon}
<meta name="robots" content="{robots}">
<meta name="author" content="Advait Consultancy">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Advait">
<meta property="og:locale" content="en_IN">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{OG}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Advait. Land. Brands. Businesses. A man walks into the Advait building at night.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{OG}">
<meta name="theme-color" content="#0D0C0A">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{fonts}" media="print" onload="this.media='all'">
<noscript><link rel="stylesheet" href="{fonts}"></noscript>
<link rel="stylesheet" href="/assets/site.css?v={asset_v('site.css')}">
<script>(function(d){{d.classList.add("js");setTimeout(function(){{if(!window.ADVAIT)d.classList.remove("js")}},2500);}})(document.documentElement)</script>
<script type="application/ld+json">{jsonld(p)}</script>
<script src="/assets/site.js?v={asset_v('site.js')}" defer></script>{home_head(p)}
</head>
<body class="k-{p['kind']}{' w-mk' if p['path'].startswith('/marketing/') else ''}">
{nav(p['path'], p['kind'] == 'home')}
<main id="main">
{main}
</main>
{footer(p['path'])}
</body>
</html>
"""


def hero(p):
    crumb = ""
    if p["crumbs"]:
        trail = ['<a href="/">Home</a>'] + [f'<a href="{u}">{n}</a>' for n, u in p["crumbs"]]
        crumb = f'<nav class="crumbs mono" aria-label="Breadcrumb">{" / ".join(trail)}</nav>'
    ctas = ""
    if p.get("ctas"):
        parts = []
        for c in p["ctas"].split(" ; "):
            label, url, style = [x.strip() for x in c.split("|")]
            parts.append(f'<a class="btn btn-{style}" href="{url}">{label}</a>')
        ctas = f'<div class="btns rv">{" ".join(parts)}</div>'
    meta = f'<p class="hero-meta mono rv">{html.escape(p["meta"])}</p>' if p.get("meta") else ""
    lede = "".join(f'<p class="lede rv">{inline(x, p["path"])}</p>' for x in p.get("lede", "").split(" // ") if x)
    cls = "hero" if p["kind"] == "home" else "hero hero-in"
    out = (f'<section class="{cls}"><div class="wrap">{crumb}'
            f'<p class="eyebrow rv">{html.escape(p["marker"])}</p>'
            f'<h1 class="rv">{inline(p["h1"], p["path"])}</h1>{lede}{ctas}{meta}</div></section>')
    if p.get("art"):
        out = out.replace('<div class="wrap">', '<div class="wrap hero-grid"><div class="hero-txt">', 1)
        out = out.replace("</div></section>", f'</div>{stack_art(p["art"])}</div></section>', 1)
        out = out.replace('class="hero hero-in"', 'class="hero hero-in hero-has-art"', 1)
    return out


def load(fp):
    raw = fp.read_text(encoding="utf-8")
    head, body = raw.split("\n---\n", 1)
    p = {}
    for ln in head.strip().split("\n"):
        k, v = ln.split(":", 1)
        p[k.strip()] = v.strip()
    p.setdefault("kind", "page")
    p["crumbs"] = [tuple(x.split("|")) for x in p["crumbs"].split(" ; ")] if p.get("crumbs") else []
    p["h1_plain"] = re.sub(r"[*]", "", p["h1"])
    p["body"] = body
    return p


def out_path(path):
    if path.endswith(".html"):
        return ROOT / path.lstrip("/")
    return ROOT / path.lstrip("/") / "index.html"


FILM = "/assets/hero/arrival"
FRAMES = "/assets/hero/m/f-"


def home_head(p):
    if p["kind"] != "home":
        return ""
    return (f'\n<link rel="preload" as="image" media="(orientation: landscape)" href="{FILM}-poster-1920.webp" '
            f'imagesrcset="{FILM}-poster-960.webp 960w, {FILM}-poster-1920.webp 1920w" imagesizes="100vw" fetchpriority="high">'
            f'\n<link rel="preload" as="image" media="(orientation: portrait)" href="{FRAMES}001.webp" fetchpriority="high">'
            f'\n<script src="/assets/hero.js?v={asset_v('hero.js')}" defer></script>')


def cine(p):
    """Home hero: a scroll-scrubbed film that ends in light, then becomes the paper page.
    Without script, or with reduced motion, it is a still first frame, the title, and the page."""
    path = p["path"]
    rings = "".join(f'<path pathLength="1" d="{d}"/>' for d in contour_paths())
    ctas = []
    for c in p["ctas"].split(" ; "):
        label, url, style = [x.strip() for x in c.split("|")]
        ctas.append(f'<a class="btn btn-{style}" href="{url}">{label}</a>')
    h1 = inline(p["h1"], path)
    nframes = len(list((ROOT / "assets" / "hero" / "m").glob("f-*.webp")))
    return f"""<section class="cine" data-cine data-film="{FILM}" data-frames="{nframes}" data-frames-src="{FRAMES}" aria-labelledby="title">
<div class="cine-stage">
<div class="cine-media" aria-hidden="true">
<div class="cine-zoom"><picture><source media="(orientation: portrait)" srcset="{FRAMES}001.webp"><img class="cine-poster" src="{FILM}-poster-1920.webp" srcset="{FILM}-poster-960.webp 960w, {FILM}-poster-1920.webp 1920w" sizes="100vw" width="1920" height="1080" alt="" fetchpriority="high"></picture><canvas class="cine-canvas"></canvas><video class="cine-video" muted playsinline disablepictureinpicture disableremoteplayback preload="none" tabindex="-1"></video></div>
<div class="sh sh-t"></div><div class="sh sh-b" data-sh="0"></div><div class="sh sh-l" data-sh="1"></div><div class="sh sh-r" data-sh="2"></div><div class="sh sh-a" data-sh="3"></div>
<div class="cine-light"><i></i><b></b></div>
</div>
<svg class="cine-rings" viewBox="0 0 1000 1000" fill="none" stroke="currentColor" aria-hidden="true">{rings}</svg>
<div class="cine-copy wrap">
<div class="band b-open" data-band="0,0,.12,.21"><p class="eyebrow">{html.escape(p["marker"])}</p><h1 id="title">{h1}</h1></div>
<p class="band b-wait" data-band=".22,.30,.40,.47" aria-hidden="true">Land. Brands. Businesses.</p>
<p class="band b-paid" data-band=".45,.53,.62,.69" aria-hidden="true">Read honestly. <em>Built with intent.</em></p>
<div class="band b-appt" data-band=".66,.72,.79,.85" aria-hidden="true"><p>By appointment.</p><span class="mono">New Delhi</span></div>
</div>
<div class="cine-settle"><div class="wrap">
<p class="eyebrow" data-s>{html.escape(p["marker"])}</p>
<p class="settle-title" data-s aria-hidden="true">{h1}</p>
<p class="lede" data-s>{inline(p["lede"], path)}</p>
<div class="btns" data-s>{" ".join(ctas)}</div>
<p class="hero-meta mono" data-s>{html.escape(p["meta"])}</p>
</div></div>
<p class="cine-cue mono" aria-hidden="true">Scroll<i></i></p>
<div class="cine-load" aria-hidden="true" hidden><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15"/><circle class="arc" cx="18" cy="18" r="15" pathLength="100"/></svg><span class="mono">Film 0%</span></div>
</div>
</section>"""


def rays():
    """Marketing motif: lines from the left edge converging on one point, the direct line."""
    lines = []
    for k in range(25):
        y = 40 + k * 38
        lines.append(f'<path d="M0 {y} L1000 500"/>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" fill="none" stroke="#000" stroke-width="1.4">'
           + "".join(lines) + '<circle cx="1000" cy="500" r="9" fill="#000"/></svg>')
    (ROOT / "assets" / "rays.svg").write_text(svg + "\n")


def contour_paths():
    """Hand-irregular contour rings, like a survey sheet. Inner ring first."""
    paths = []
    for hill, (cx, cy, base, n, ph) in enumerate([(540, 500, 40, 12, 0.4)]):
        for k in range(n):
            r0 = base + k * 38
            pts = []
            for s in range(0, 73):
                a = s / 72 * 2 * math.pi
                r = r0 * (1 + 0.085 * math.sin(3 * a + ph + k * 0.21) + 0.05 * math.sin(5 * a + 1.3 + k * 0.17)
                          + 0.03 * math.sin(2 * a + 2.0 - k * 0.12))
                pts.append((cx + k * 4 + r * math.cos(a), cy - k * 3 + r * 0.82 * math.sin(a)))
            d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
            paths.append(d)
    return paths


def contours():
    """The hero motif for inner pages, as a mask image."""
    paths = [f'<path d="{d}"/>' for d in contour_paths()]
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" fill="none" stroke="#000" '
           'stroke-width="1.3" stroke-linejoin="round">' + "".join(paths) + "</svg>")
    (ROOT / "assets" / "contours.svg").write_text(svg)


def visible_text(doc):
    doc = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", doc, flags=re.S)
    doc = re.sub(r"<[^>]+>", " ", doc)
    return html.unescape(doc)


def words(doc):
    m = re.search(r"<main[^>]*>(.*)</main>", doc, re.S)
    return len(re.findall(r"[\w₹’'%–-]+", visible_text(m.group(1))))


LEGACY = ROOT / "_src" / "legacy" / "notes"


def notes_pages():
    """Insights: the corridor notes keep their words, and now wear the site's own shell."""
    out = {}
    for src in sorted(LEGACY.rglob("index.html")):
        raw = src.read_text(encoding="utf-8")
        rel = src.parent.relative_to(LEGACY)
        path = "/notes/" + ("" if str(rel) == "." else str(rel) + "/")
        title = html.unescape(re.search(r"<title>(.*?)</title>", raw, re.S).group(1)).split(" \u00b7 ")[0].strip()
        desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', raw).group(1))
        if len(desc) > 155:
            desc = desc[:152].rsplit(" ", 1)[0].rstrip(",;:") + "."
        lds = re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)
        body = raw[raw.find("<main"):raw.find("</main>")]
        body = body[body.find(">") + 1:]
        body = (body.replace('href="/#threshold">\u2192 Advait Capital', 'href="/services/">\u2192 The real estate practice')
                    .replace('href="/#threshold"', 'href="/services/"')
                    .replace('>\u2192 The Advisory<', '>\u2192 Home<'))
        h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S).group(1)).strip()
        if path == "/notes/":
            title, crumbs = "Insights: Infrastructure and Land Value | Advait", []
            body = body.replace("<h1>Corridor Notes</h1>", "<h1>Insights</h1>").replace(">Thinking, published<", ">Corridor notes<")
            h1 = "Insights"
        else:
            title = (title + " | Advait") if len(title) <= 51 else title
            crumbs = [("Insights", "/notes/")]
            body = body.replace('<div class="wrap">', '<div class="wrap"><nav class="crumbs mono" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/notes/">Insights</a></nav>', 1)
        body = body.replace("<h1>", '<h1 class="rv">', 1)
        pg = {"path": path, "title": title, "desc": desc, "kind": "note", "crumbs": crumbs, "h1": h1, "h1_plain": h1}
        doc = page_html(pg, f'<div class="note-a">{body}</div>')
        extra = "".join(f'<script type="application/ld+json">{x.strip()}</script>\n' for x in lds if "BreadcrumbList" not in x)
        doc = doc.replace("</head>", extra + "</head>", 1)
        fp = out_path(path)
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(doc, encoding="utf-8")
        out[path] = (pg, doc)
    return out


def doc_cta(p):
    """A sticky offer beside long pages, shown on wide screens only."""
    if p["kind"] == "mservice":
        return ('<aside class="doc-cta"><div class="dc-card"><p class="eyebrow">Free growth audit</p>'
                '<p class="dc-t">See how your brand is <em>found, seen and chosen.</em></p>'
                '<p class="dc-l">A written read of where you stand today, and what we would change first.</p>'
                f'<a class="btn btn-solid btn-sm" href="{MK_READ}">Get the free audit →</a>'
                f'<a class="btn btn-line btn-sm" href="{wa(MK_WA)}" rel="noopener">WhatsApp</a></div></aside>')
    return ('<aside class="doc-cta"><div class="dc-card"><p class="eyebrow">Ground Session · ₹15,000</p>'
            '<p class="dc-t">Bring the land. <em>Leave with a plan.</em></p>'
            '<p class="dc-l">60 to 75 minutes on your land, your paper and your options. Credited in full against any mandate.</p>'
            '<a class="btn btn-solid btn-sm" href="/engage/">Start a conversation →</a>'
            f'<a class="btn btn-line btn-sm" href="{wa("Hello Advait. I would like to book a Ground Session.")}" rel="noopener">WhatsApp</a></div></aside>')


def main():
    contours()
    rays()
    pages = [load(fp) for fp in sorted(CONTENT.glob("*.txt"))]
    built = {}
    for p in pages:
        body = render(p["body"], p["path"])
        if p["kind"] in ("service", "region", "atlas", "mservice") or p["path"] in ("/approach/", "/privacy/", "/disclaimer/", "/circle/"):
            heads = re.findall(r'<section class="[^"]*" id="([^"]+)"><div class="wrap"><h2 class="rv">(.*?)</h2>', body)
            toc = "".join(f'<li><a href="#{i}">{re.sub("<[^>]+>", "", t)}</a></li>' for i, t in heads)
            body = (f'<div class="doc wrap"><aside class="toc"><p class="toc-h">On this page</p><ol>{toc}</ol></aside>'
                    f'<div class="doc-body">{body}</div>{doc_cta(p)}</div>')
        if p["kind"] in ("service", "mservice"):
            p.setdefault("art", "mk" if p["kind"] == "mservice" else "re")
        main_html = (cine(p) if p["kind"] == "home" else hero(p)) + "\n" + body
        doc = page_html(p, main_html)
        fp = out_path(p["path"])
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(doc, encoding="utf-8")
        built[p["path"]] = (p, doc)
    built.update(notes_pages())

    # sitemap: every built page plus the existing notes and desk
    urls = [path for path, (p, _) in built.items() if p["kind"] != "404"]
    upd = {path: p.get("updated", TODAY) for path, (p, _) in built.items()}
    for fp in [ROOT / "notes" / "yeida-jewar-corridor" / "dossier" / "index.html", ROOT / "desk" / "index.html"]:
        urls.append("/" + str(fp.parent.relative_to(ROOT)) + "/")
    order = lambda u: (u != "/", u.count("/"), u)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in sorted(set(urls), key=order):
        pr = "1.0" if u == "/" else ("0.8" if u.count("/") <= 2 else "0.6")
        sm.append(f"  <url><loc>{SITE}{u}</loc><lastmod>{upd.get(u, TODAY)}</lastmod><priority>{pr}</priority></url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n")

    qa(built, urls)


def qa(built, urls):
    problems, report = [], []
    titles, descs, h1s = {}, {}, {}
    ban_re = re.compile(r"(?<![\w-])(" + "|".join(re.escape(b) for b in BANNED) + r")(?![\w-])", re.I)
    tell_re = re.compile(r"\b(" + "|".join(re.escape(b) for b in TELLS) + r")\b", re.I)
    for path, (p, doc) in built.items():
        if len(p["title"]) > 60: problems.append(f"{path}: title {len(p['title'])} chars")
        if len(p["desc"]) > 155: problems.append(f"{path}: description {len(p['desc'])} chars")
        for store, key in ((titles, "title"), (descs, "desc"), (h1s, "h1_plain")):
            if p[key] in store: problems.append(f"{path}: duplicate {key} with {store[p[key]]}")
            store[p[key]] = path
        if doc.count("<h1") != 1: problems.append(f"{path}: {doc.count('<h1')} h1 tags")
        text = visible_text(doc)
        scan = re.sub(r"best answer", "", text, flags=re.I)
        scan = re.sub(r"[Ww]orking landscapes?", "", scan)
        if p["kind"] == "note":
            scan = ""
        for m in ban_re.finditer(scan):
            problems.append(f"{path}: banned word '{m.group(1)}' …{scan[max(0, m.start()-40):m.end()+30].strip()!r}")
        for m in tell_re.finditer(scan):
            problems.append(f"{path}: stock word '{m.group(1)}'")
        if p["kind"] != "404" and "we should speak" not in text.lower():
            problems.append(f"{path}: problem-first footer line missing")
        if "Jewar" in p["h1_plain"] and path != "/regions/yamuna-expressway/" and p["kind"] != "note":
            problems.append(f"{path}: Jewar in H1")
        if path == "/" and re.search(r"Jewar", doc.split("</head>")[0] + text[:2500]):
            problems.append("/: Jewar in homepage meta or hero")
        for href in re.findall(r'href="(/[^"]*)"', doc):
            target = href.split("#")[0].split("?")[0]
            if not target or target.startswith("//"):
                continue
            f = ROOT / target.lstrip("/")
            if not (f.is_file() or (f / "index.html").is_file()):
                problems.append(f"{path}: broken link {href}")
        w = words(doc)
        report.append((path, p["kind"], w, p.get("primary", "")))
        ranges = {"service": (900, 1400), "region": (900, 1300), "atlas": (1000, 1600), "mservice": (330, 1100)}
        if p["kind"] in ranges:
            lo, hi = ranges[p["kind"]]
            if not lo <= w <= hi:
                problems.append(f"{path}: {w} words, target {lo}-{hi}")
    js = (ROOT / "assets" / "site.js").read_text()
    js_copy = js.split("};", 1)[1]  # everything after the CONFIG block
    for m in ban_re.finditer(re.sub(r"best answer", "", js_copy)):
        problems.append(f"site.js copy: banned word '{m.group(1)}'")
    size = sum((ROOT / "assets" / f).stat().st_size for f in ("site.css", "site.js", "hero.js"))
    for path, (p, doc) in built.items():
        if "\u2014" in re.sub(r"<!--.*?-->", "", doc) and p.get("updated") == "2026-12-20" and path.startswith("/marketing/"):
            problems.append(f"{path}: em dash in new marketing copy")

    lines = ["# Build report", "", f"Generated {TODAY} by `_src/build.py`.", "",
             f"CSS + JS combined: {size/1024:.1f} KB (budget 60 KB).", "",
             "| Page | Type | Words in main | Primary keyword |", "|---|---|---:|---|"]
    lines += [f"| `{a}` | {b} | {c} | {d} |" for a, b, c, d in sorted(report)]
    lines += ["", "## TODO-VERIFY", "",
              "Each fact below is published with its source and date, and carries a `<!-- TODO-VERIFY -->` marker in the page source. Check it against the primary source, then delete the marker in `_src/content`.", ""]
    cur = None
    for path, note in TV:
        if path != cur:
            lines += ["", f"### `{path}`"]; cur = path
        lines.append(f"- {note}")
    lines += ["", "## Open items", "",
              "- CONFIG in `/assets/site.js`: set BOOKING_URL, PAYMENT_URL and WEB3FORMS_KEY. Until then every form and booking button falls back to WhatsApp.",
              "- Search Console and Bing: prefer DNS verification for the domain property; CONFIG verification is injected by script.",
              "- Developer Atlas: next wave of five per brief section 8, after checking each developer is active and solvent.",
              "- Keyword volumes: validate in Keyword Planner and Search Console before final assignment."]
    (ROOT / "_src" / "REPORT.md").write_text("\n".join(lines) + "\n")

    print(f"Built {len(built)} pages, sitemap {len(set(urls))} URLs, CSS+JS {size/1024:.1f} KB, TODO-VERIFY {len(TV)}")
    for path, kind, w, kw in sorted(report):
        print(f"  {w:5d}  {kind:8s} {path}")
    if problems:
        print("\nQA PROBLEMS:")
        for pr in problems:
            print("  -", pr)
    else:
        print("\nQA: clean")


if __name__ == "__main__":
    main()
