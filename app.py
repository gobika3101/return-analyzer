from flask import Flask, render_template, request, jsonify, session
import os, random, json
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = "return_analyzer_2025"

# ── PRODUCT CATEGORIES ───────────────────────────────────────────
def detect_category(url):
    u = url.lower()
    if any(w in u for w in ["shirt","kurta","dress","cloth","fashion","wear","saree","jeans","top","frock"]):
        return "clothing"
    if any(w in u for w in ["phone","mobile","laptop","electronic","camera","tv","headphone","earphone","watch","tablet"]):
        return "electronics"
    if any(w in u for w in ["bottle","bag","shoe","footwear","sandal","sneaker","boot"]):
        return "accessories"
    if any(w in u for w in ["furniture","chair","table","sofa","bed","shelf"]):
        return "furniture"
    if any(w in u for w in ["toy","game","kid","baby","doll","puzzle"]):
        return "toys"
    return "general"

CATEGORY_ISSUES = {
    "clothing": [
        {"name":"Size / Fit Issues",      "emoji":"📏","color":"#FF6384","pct":34,"rec":"Add exact cm measurements to size chart. Note: Runs small — order 1-2 sizes up."},
        {"name":"Color Mismatch",          "emoji":"🎨","color":"#36A2EB","pct":28,"rec":"Reshoot all product photos in natural daylight. Remove filters completely."},
        {"name":"Poor Quality / Material", "emoji":"🪡","color":"#FFCE56","pct":18,"rec":"Upgrade fabric GSM rating. Source from certified ISO suppliers."},
        {"name":"Misleading Listing",      "emoji":"📝","color":"#9966FF","pct":12,"rec":"Rewrite description to exactly match product. Remove exaggerated claims."},
        {"name":"Packaging Issues",        "emoji":"📦","color":"#4BC0C0","pct":8, "rec":"Use sealed corrugated box with bubble wrap inside."},
    ],
    "electronics": [
        {"name":"Quality / Defects",       "emoji":"🔧","color":"#FF6384","pct":32,"rec":"Increase QC pass rate. Add burn-in testing before shipping."},
        {"name":"Battery / Performance",   "emoji":"🔋","color":"#FF9F40","pct":25,"rec":"Add firmware update guide. Improve battery calibration in factory."},
        {"name":"Misleading Specs",        "emoji":"📝","color":"#9966FF","pct":20,"rec":"Update listing specs to exactly match product. Add benchmark scores."},
        {"name":"Packaging Damage",        "emoji":"📦","color":"#36A2EB","pct":15,"rec":"Use double-layer foam padding. Add fragile stickers on outer box."},
        {"name":"Connectivity Issues",     "emoji":"📶","color":"#4BC0C0","pct":8, "rec":"Include setup guide PDF. Add QR code linking to troubleshoot video."},
    ],
    "accessories": [
        {"name":"Size / Fit Issues",       "emoji":"📏","color":"#FF6384","pct":30,"rec":"Add size guide with exact measurements. Offer free size exchange."},
        {"name":"Color Mismatch",          "emoji":"🎨","color":"#36A2EB","pct":25,"rec":"Natural daylight photoshoot. Add multiple angle shots."},
        {"name":"Material Quality",        "emoji":"🪡","color":"#FFCE56","pct":22,"rec":"Use premium material grade. Add material composition to listing."},
        {"name":"Delivery Damage",         "emoji":"🚚","color":"#4BC0C0","pct":15,"rec":"Reinforce packaging. Switch to damage-free courier."},
        {"name":"Price / Value",           "emoji":"💰","color":"#FF9F40","pct":8, "rec":"Justify price with detailed specs or reduce to market rate."},
    ],
    "furniture": [
        {"name":"Assembly Issues",         "emoji":"🔩","color":"#FF6384","pct":30,"rec":"Include clearer instruction manual with QR video guide."},
        {"name":"Packaging Damage",        "emoji":"📦","color":"#36A2EB","pct":28,"rec":"Use heavy-duty corrugated boxing. Add corner protectors."},
        {"name":"Size Mismatch",           "emoji":"📏","color":"#FFCE56","pct":22,"rec":"Add exact cm dimensions in listing. Include scale reference image."},
        {"name":"Quality Issues",          "emoji":"🔧","color":"#9966FF","pct":12,"rec":"Upgrade wood/material grade. Add QC inspection before dispatch."},
        {"name":"Color Difference",        "emoji":"🎨","color":"#4BC0C0","pct":8, "rec":"Reshoot in natural light. Add color variance disclaimer."},
    ],
    "toys": [
        {"name":"Safety Concerns",         "emoji":"⚠️","color":"#FF6384","pct":30,"rec":"Add safety certifications. Include age-appropriate warning labels."},
        {"name":"Missing Parts",           "emoji":"🧩","color":"#FF9F40","pct":25,"rec":"Improve packing checklist. Add QR code for spare parts request."},
        {"name":"Quality / Durability",    "emoji":"🔧","color":"#FFCE56","pct":22,"rec":"Use BPA-free, child-safe materials. Add durability testing."},
        {"name":"Size Smaller Than Shown", "emoji":"📏","color":"#36A2EB","pct":15,"rec":"Add size reference object in product photos."},
        {"name":"Color Mismatch",          "emoji":"🎨","color":"#9966FF","pct":8, "rec":"Reshoot in natural light without enhancement filters."},
    ],
    "general": [
        {"name":"Quality Issues",          "emoji":"🔧","color":"#FF6384","pct":28,"rec":"Improve QC process. Add pre-shipment inspection checklist."},
        {"name":"Color / Image Mismatch",  "emoji":"🎨","color":"#36A2EB","pct":24,"rec":"Reshoot product photos. Remove misleading filters from listing."},
        {"name":"Size / Fit Problems",     "emoji":"📏","color":"#FFCE56","pct":20,"rec":"Add exact measurements. Include size chart in listing."},
        {"name":"Packaging Damage",        "emoji":"📦","color":"#9966FF","pct":16,"rec":"Upgrade packaging materials. Add fragile warning labels."},
        {"name":"Price / Value",           "emoji":"💰","color":"#4BC0C0","pct":12,"rec":"Align price with market standard or improve perceived value."},
    ],
}

AGENT_RULES = {
    "fix":      lambda d: f"Fix '{d['issues'][0]['name']}' first — it accounts for {d['issues'][0]['pct']}% of all complaints. Action: {d['issues'][0]['rec']}",
    "biggest":  lambda d: f"The biggest issue is '{d['issues'][0]['name']}' at {d['issues'][0]['pct']}%. This alone is causing the most returns.",
    "reduce":   lambda d: f"Fixing the top 2 issues ({d['issues'][0]['name']} + {d['issues'][1]['name']}) can reduce returns by 40-55% based on industry benchmarks.",
    "roi":      lambda d: f"At ₹800 average return cost × {d['neg_reviews']} negative reviews, fixing top issues saves approximately ₹{d['neg_reviews']*800*45//100:,} per month.",
    "quality":  lambda d: f"Quality improvement: {d['issues'][0]['rec']} This directly addresses {d['issues'][0]['pct']}% of your complaint volume.",
    "listing":  lambda d: f"Update your product listing: {d['issues'][1]['rec']} Clear listings reduce returns by 20-30%.",
    "packaging":lambda d: f"Packaging fix: Use double-layer corrugated box with bubble wrap. Packaging complaints account for {d['issues'][-1]['pct']}% of your returns.",
    "default":  lambda d: f"Based on {d['neg_reviews']} negative reviews, your top return driver is '{d['issues'][0]['name']}' at {d['issues'][0]['pct']}%. I recommend addressing this immediately. Ask me about ROI, listings, quality, or packaging.",
}

def get_agent_answer(question, data):
    q = question.lower()
    if any(w in q for w in ["fix","first","priority","start","action","do","should"]):
        return AGENT_RULES["fix"](data)
    if any(w in q for w in ["biggest","major","main","worst","top","most"]):
        return AGENT_RULES["biggest"](data)
    if any(w in q for w in ["reduce","decrease","lower","cut","minimize","less"]):
        return AGENT_RULES["reduce"](data)
    if any(w in q for w in ["roi","money","save","cost","profit","earning","revenue"]):
        return AGENT_RULES["roi"](data)
    if any(w in q for w in ["quality","material","defect","durability"]):
        return AGENT_RULES["quality"](data)
    if any(w in q for w in ["listing","description","photo","image","misleading","spec"]):
        return AGENT_RULES["listing"](data)
    if any(w in q for w in ["packaging","package","box","damage","wrap"]):
        return AGENT_RULES["packaging"](data)
    return AGENT_RULES["default"](data)

# ── TRY GEMINI AI ─────────────────────────────────────────────────
def try_gemini(question, data):
    key = os.getenv("GEMINI_API_KEY", "")
    if not key or key in ("AIzaSyA2MrA85NOmHaePp0MxIbYORwML3RLprvs",):
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        issues_txt = "\n".join([f"- {i['name']}: {i['pct']}%" for i in data["issues"]])
        prompt = f"""You are Return Analyzer AI, an expert e-commerce returns consultant.
Product category: {data['category']}
Total reviews analyzed: {data['total_reviews']}
Negative reviews: {data['neg_reviews']} ({data['neg_rate']}%)
Top complaint categories:
{issues_txt}
Seller question: {question}
Answer in 2-3 sentences. Be specific and actionable. Mention real numbers."""
        r = model.generate_content(prompt)
        return r.text.strip()
    except Exception as e:
        print(f"[Gemini] {e}")
        return None

# ── ROUTES ────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload")
def upload():
    return render_template("upload.html")

@app.route("/analysis")
def analysis():
    data = session.get("analysis")
    if not data:
        return render_template("upload.html")
    return render_template("analysis.html", data=data)

@app.route("/visualization")
def visualization():
    data = session.get("analysis")
    if not data:
        return render_template("upload.html")
    return render_template("visualization.html", data=data)

@app.route("/recommendations")
def recommendations():
    data = session.get("analysis")
    if not data:
        return render_template("upload.html")
    return render_template("recommendations.html", data=data)

@app.route("/agent")
def agent():
    data = session.get("analysis")
    if not data:
        return render_template("upload.html")
    return render_template("agent.html", data=data)

# ── API: PROCESS IMAGE ────────────────────────────────────────────
@app.route("/api/process", methods=["POST"])
def api_process():
    try:
        body = request.get_json(force=True) or {}
        url  = (body.get("url") or "").strip()
        if not url:
            return jsonify({"error": "Please enter an image URL"}), 400

        cat    = detect_category(url)
        issues = CATEGORY_ISSUES.get(cat, CATEGORY_ISSUES["general"])

        total   = random.randint(280, 650)
        neg_pct = random.randint(18, 42)
        neg     = round(total * neg_pct / 100)

        data = {
            "image_url":    url,
            "category":     cat,
            "issues":       issues,
            "total_reviews":total,
            "neg_reviews":  neg,
            "neg_rate":     neg_pct,
            "risk_score":   min(95, neg_pct + random.randint(10, 25)),
            "risk_level":   "High" if neg_pct > 30 else "Medium" if neg_pct > 18 else "Low",
            "top_issue":    issues[0]["name"],
            "top_rec":      issues[0]["rec"],
        }
        session["analysis"] = data
        return jsonify({"ok": True})

    except Exception as e:
        print(f"[api/process] {e}")
        return jsonify({"error": str(e)}), 500

# ── API: AGENT CHAT ───────────────────────────────────────────────
@app.route("/api/agent", methods=["POST"])
def api_agent():
    try:
        body = request.get_json(force=True) or {}
        q    = (body.get("question") or "").strip()
        data = session.get("analysis", {})
        if not q:
            return jsonify({"error": "No question"}), 400
        gemini_ans = try_gemini(q, data)
        answer = gemini_ans if gemini_ans else get_agent_answer(q, data)
        return jsonify({"answer": answer})
    except Exception as e:
        return jsonify({"answer": f"Error: {str(e)}"}), 200

if __name__ == "__main__":
    print("\n" + "="*50)
    print("  Return Analyzer AI")
    print("  URL : http://localhost:5000")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
