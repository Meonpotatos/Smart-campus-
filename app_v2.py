"""Campus resource dashboard. Run with:  python -m streamlit run app_v2.py"""
import html
import importlib
from urllib.parse import quote

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import resources
from campus_view import campus_html
from flowchart_view import flowchart_html
from safety import check_safety
from scenery import scenery

brain = importlib.import_module("3_predict_and_explain")

# (block, floors, rooms per floor, tag). Room kinds pick the model's room type.
KINDS = {"class": ("Room_101", 0.4), "lab": ("Lab_A", 1.2), "hall": ("Auditorium", 2.0), "server": ("Server_Room", 5.5)}
PLAN = {"MV Block": (4, 4, "MV"), "Lab Block": (3, 3, "LAB"), "BSN Block": (4, 3, "BSN")}
NIGHT_HOURS = [22, 23, 0, 1, 2, 3, 4, 5]


def build_rooms():
    rooms = []
    for block, (floors, per, tag) in PLAN.items():
        for f in range(1, floors + 1):
            for i in range(per):
                kind = "lab" if block == "Lab Block" else "class"
                if block == "BSN Block" and f == 1:
                    kind = ["hall", "server", "class"][i]
                rooms.append({"id": f"{tag}{f}{i}", "name": f"{tag} {f}0{i + 1}", "block": block,
                              "floor": f, "idx": i, "kind": kind})
    return rooms


ROOMS = build_rooms()


def simulate_profile():
    """Made-up readings for every room and hour of a normal day."""
    rows = []
    for n, room in enumerate(ROOMS):
        base = KINDS[room["kind"]][1]
        server = room["kind"] == "server"
        for h in range(24):
            busy = (not server) and 9 <= h < 16 and n % 3 != 2
            people = 18 + (n * 7) % 25 if busy else 0
            expected = base + 2.5 * busy + people * 0.05 + (900 if 8 <= h <= 18 else 20) / 1000 * 0.3 + 1.05
            extra = 0.1 if busy else 0.05
            if server:
                extra = 3.0
            elif not busy and 9 <= h < 16 and n % 2 == 0:
                extra = 4.5          # empty room left running in the daytime
            elif n % 4 == 1 and (h >= 20 or h < 6):
                extra = 3.5          # lights and AC left on overnight
            rows.append({"room": room["name"], "hour": h, "people": people, "cls": int(busy),
                         "kwh": round(expected + extra, 2)})
    return pd.DataFrame(rows)


def read_upload(file):
    """CSV with columns room, hour, kwh. Optional: people, class."""
    df = pd.read_csv(file)
    df.columns = [c.strip().lower() for c in df.columns]
    if not {"room", "hour", "kwh"} <= set(df.columns):
        raise ValueError("the file needs the columns room, hour and kwh")
    df["room"] = df["room"].astype(str).str.strip()
    for col in ("hour", "kwh"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["hour", "kwh"])
    df = df[(df["hour"] >= 0) & (df["hour"] <= 23) & (df["kwh"] >= 0)].copy()
    df["hour"] = df["hour"].astype(int)
    df["people"] = pd.to_numeric(df["people"], errors="coerce") if "people" in df else float("nan")
    df["cls"] = pd.to_numeric(df["class"], errors="coerce") if "class" in df else float("nan")
    return df[["room", "hour", "kwh", "people", "cls"]]


def table_rows(hour, data, real):
    by = {(r.room, r.hour): r for r in data.itertuples()}
    out = []
    for room in ROOMS:
        rec = by.get((room["name"], hour))
        kwh = rec.kwh if rec is not None else float("nan")
        people = rec.people if rec is not None else float("nan")
        cls = rec.cls if rec is not None else float("nan")
        if pd.isna(cls):  # no class column: assume a class whenever people are present
            cls = 1 if (not pd.isna(people) and people > 0) else 0
        out.append({"Room": room["name"], "Block": room["block"], "Class": bool(cls),
                    "Exam": (not real) and room["id"] == "MV20" and 9 <= hour < 16,
                    "People": 0 if pd.isna(people) else people, "Meter kWh": kwh,
                    "Sensor working": not pd.isna(people)})
    return pd.DataFrame(out)


st.set_page_config(page_title="Smart Campus Operations", page_icon="🌿", layout="wide")


def page_background(night):
    """Solid sun or moon, clouds, birds, hills and trees behind the app, plus top bar and tab styling."""
    from urllib.parse import quote
    palette = ("#0C3C01", "#2f4a26", "#1d3a12") if night else ("#5B6D49", "#A2AC82", "#0C3C01")
    trunk = "#14130c" if night else "#2E2D1D"
    trees = "".join(
        f'<rect x="{x - 5}" y="{y}" width="10" height="{r + 70}" fill="{trunk}"/>'
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{palette[i % 3]}"/>'
        f'<circle cx="{x + 16}" cy="{y - 12}" r="{r * .68:.0f}" fill="{palette[(i + 1) % 3]}"/>'
        for i, (x, y, r) in enumerate((30 + i * 90, 780 - (i % 3) * 16, 52 + (i % 4) * 10) for i in range(18)))
    hills = (f'<path d="M0 690 Q300 610 600 680 T1200 660 T1600 680 V900 H0Z" fill="{"#0C3C01" if night else "#A2AC82"}"/>'
             f'<path d="M0 770 Q400 720 800 770 T1600 760 V900 H0Z" fill="{"#16250f" if night else "#5B6D49"}"/>')
    glow = "#ffffff" if night else "#fff3b0"
    ray = "#ffffff" if night else "#f4c542"
    rays = "".join(f'<polygon points="1380,100 {620 + k * 170},900 {700 + k * 170},900" fill="{ray}" opacity="{.10 if night else .16}"/>'
                   for k in range(6))
    stars = "".join(f'<circle cx="{(i * 193) % 1600}" cy="{20 + (i * 71) % 420}" r="{1.8 + (i % 3) * .9}" fill="#F1F2ED" opacity="{.55 + (i % 4) * .15:.2f}"/>'
                    for i in range(70)) if night else ""
    body = ('<circle cx="1380" cy="100" r="62" fill="#F1F2ED"/><circle cx="1360" cy="86" r="11" fill="#d6d8cb"/>'
            '<circle cx="1402" cy="118" r="14" fill="#d6d8cb"/><circle cx="1398" cy="76" r="8" fill="#d6d8cb"/>'
            if night else '<circle cx="1380" cy="100" r="68" fill="#f4c542"/>')
    sky = ("#232318", "#16250f") if night else ("#b7d3c2", "#F1F2ED")
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMax slice">'
           f'<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/>'
           f'<stop offset="1" stop-color="{sky[1]}"/></linearGradient>'
           f'<radialGradient id="g"><stop offset="0" stop-color="{glow}" stop-opacity=".95"/>'
           f'<stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient></defs>'
           f'<rect width="1600" height="900" fill="url(#sk)"/>{stars}{rays}'
           f'<circle cx="1380" cy="100" r="230" fill="url(#g)"/>{body}{hills}'
           f'{scenery(night, 1600, 900, 0.95)}{trees}</svg>')
    page, title, muted = ("#2E2D1D", "#F1F2ED", "#A2AC82") if night else ("#F1F2ED", "#000000", "#1a1a1a")
    bar = "rgba(46,45,29,.94)" if night else "rgba(241,242,237,.96)"
    panel = "rgba(35,35,24,.62)" if night else "rgba(241,242,237,.6)"
    css = f"""
    .stApp{{background:{page} url('data:image/svg+xml;utf8,{quote(svg)}') no-repeat bottom / cover fixed;}}
    .block-container{{padding-top:3.2rem;background:{panel};border-radius:14px}}
    .topbar{{display:flex;align-items:center;gap:12px;margin-bottom:6px}}
    .topbar b{{font-size:1.6rem;line-height:1.1;color:{title}}} .topbar span{{display:block;font-size:.85rem;color:{muted}}}
    .stTabs [data-baseweb="tab-list"]{{gap:2px;border-bottom:2px solid #A2AC82;position:sticky;top:3rem;z-index:50;
        background:{bar};backdrop-filter:blur(4px);flex-wrap:wrap}}
    .stTabs [data-baseweb="tab"]{{font-weight:600;padding:.55rem 1rem}}
    .stTabs [data-baseweb="tab-highlight"]{{background:#5B6D49;height:3px}}"""
    if not night:  # black text by day so everything is easy to read
        css += """
        .stApp,.stApp p,.stApp label,.stApp li,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp td,
        [data-testid="stMarkdownContainer"],[data-testid="stMetricValue"],[data-testid="stMetricLabel"],
        [data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"],.stTabs [data-baseweb="tab"]{color:#000000 !important}
        .stTabs [aria-selected="true"]{color:#0C3C01 !important}"""
    else:
        css += """
        .stApp p,.stApp label,.stApp li,.stApp h1,.stApp h2,.stApp h3,.stApp h4,
        [data-testid="stMetricValue"],[data-testid="stMetricLabel"],[data-testid="stCaptionContainer"]{color:#F1F2ED !important}
        [data-testid="stSidebar"]{background:#16250f !important} [data-testid="stHeader"]{background:transparent}
        [data-testid="stVerticalBlockBorderWrapper"]{border-color:#5B6D49 !important}
        .stTabs [data-baseweb="tab"]{color:#F1F2ED} .stButton button,.stDownloadButton button{background:#2E2D1D;color:#F1F2ED;border-color:#A2AC82}
        [data-baseweb="input"],[data-baseweb="select"]>div{background:#2E2D1D !important}
        [data-baseweb="input"] input,[data-baseweb="select"] *{color:#F1F2ED !important} .stApp a{color:#A2AC82 !important}
        .stApp [data-testid="stMetricDelta"]{background:rgba(241,242,237,.18) !important;border-radius:999px;padding:0 8px}
        .stApp [data-testid="stMetricDelta"] *{color:#F1F2ED !important}"""
    # message boxes keep their pale colours in both modes, so their text must stay dark
    css += """
    .stApp [data-testid="stAlert"] *,.stApp [data-testid="stAlertContainer"] *{color:#1b1b1b !important}"""
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    st.markdown('<div class="topbar"><svg width="38" height="38" viewBox="0 0 36 36"><circle cx="18" cy="18" r="18" fill="#5B6D49"/>'
                '<path d="M9 25 C9 14 18 9 28 9 C28 20 21 27 10 26 Z" fill="#F1F2ED"/></svg>'
                "<div><b>Smart Campus Operations</b><span>Team SAMOSA · CODERED'26 · saves power and water, "
                "with a person always in charge</span></div></div>", unsafe_allow_html=True)


mode = st.sidebar.radio("Appearance", ["Day", "Night", "Auto"], horizontal=True,
                        help="Auto switches to night before 6:00 and from 19:00, using the hour slider below.")
_hour = st.session_state.get("hour", 11)
night = mode == "Night" or (mode == "Auto" and (_hour < 6 or _hour >= 19))
page_background(night)


def notice(kind, text):
    """A coloured message box with text that is readable in both day and night."""
    look = {"error": ("#fde3b8", "#000000", "#e0a030", "#4a3510"), "success": ("#dcead0", "#000000", "#5B6D49", "#16360f"),
            "info": ("#e4e8d9", "#000000", "#A2AC82", "#2E2D1D")}[kind]
    bg, fg = (look[3], "#F1F2ED") if night else (look[0], look[1])
    st.markdown(f'<div style="background:{bg};color:{fg};border-left:6px solid {look[2]};padding:.7rem 1rem;'
                f'border-radius:8px;margin:.4rem 0">{html.escape(text)}</div>', unsafe_allow_html=True)


@st.cache_data(ttl=600)
def weather_now():
    return brain.get_weather()


@st.cache_data(ttl=600)
def forecast():
    return resources.hourly_forecast()


st.sidebar.header("Conditions")
hour = st.sidebar.slider("Hour of day", 0, 23, 11, key="hour")
campus = st.sidebar.number_input("People on campus", 0, 2000, 900 if 8 <= hour <= 18 else 20, key=f"campus{hour}")
if st.sidebar.toggle("Type the weather myself"):
    weather = {"temp_c": st.sidebar.slider("Temperature °C", 15.0, 40.0, 28.0),
               "humidity": st.sidebar.slider("Humidity %", 20, 95, 60), "source": "entered by hand"}
else:
    weather = weather_now()
st.sidebar.write(f"{weather['temp_c']} °C, {weather['humidity']:.0f}% ({weather['source']})")

st.sidebar.header("Real data")
sample = simulate_profile()
upload = st.sidebar.file_uploader("Electricity CSV", type="csv",
                                  help="Columns: room, hour (0-23), kwh. Optional: people, class (0 or 1). One row per room per hour.")
st.sidebar.download_button("Download a sample CSV", sample.rename(columns={"cls": "class"}).to_csv(index=False),
                           "sample_campus.csv", mime="text/csv")
data, source, real = sample, "sample", False
if upload:
    try:
        data, source, real = read_upload(upload), upload.name, True
        matched = data["room"].isin([r["name"] for r in ROOMS]).sum()
        st.sidebar.success(f"{len(data)} rows read, {matched} match our room names")
        if not matched:
            st.sidebar.warning("No room names match. Use names like MV 101, LAB 201 or BSN 303.")
    except Exception as err:
        st.sidebar.error(f"Could not read the file: {err}")

st.sidebar.header("Who gets alerts")
contact = st.sidebar.text_input("Name", "Facilities manager")
email = st.sidebar.text_input("Email")
phone = "".join(ch for ch in st.sidebar.text_input("WhatsApp number", placeholder="919876543210") if ch.isdigit())

st.session_state.setdefault("log", {})
st.session_state.setdefault("alerts", [])
energy, campus3d, nightcheck, alerts, water, solar, outlook, roadmap, howto = st.tabs(
    ["Block map", "3D campus", "Night check", "Alerts", "Water", "Solar", "Forecast", "Roadmap", "How it works"])

block_alerts = {b: [] for b in PLAN}
with energy:
    st.write(f"Data: {'your file ' + source if real else 'simulated sample'}. Edit any room below. "
             "The map, the 3D campus and the roadmap all update.")
    table = st.data_editor(table_rows(hour, data, real), hide_index=True, disabled=["Room", "Block"],
                           height=300, key=f"table-{hour}-{source}")

    results, status = {}, {}
    for room, (_, row) in zip(ROOMS, table.iterrows()):
        proxy = KINDS[room["kind"]][0]
        reading = {"room_name": proxy, "room_type": proxy if room["kind"] == "server" else "Classroom",
                   "hour": hour, "scheduled_class": row["Class"], "has_exam": row["Exam"],
                   "class_occupancy": row["People"] if row["Sensor working"] else None,
                   "campus_occupancy": campus, "actual_kwh": row["Meter kWh"]}
        res = brain.analyse(reading, weather)
        res["message"] = res["message"].replace(proxy, room["name"])
        results[room["id"]] = res
        if not row["Sensor working"]:
            status[room["id"]] = "unknown"
        elif res["status"] == "recommend":
            status[room["id"]] = "waste"
        elif room["kind"] == "server":
            status[room["id"]] = "protected"
        elif row["Class"] or row["Exam"] or row["People"] > 0:
            status[room["id"]] = "active"
        else:
            status[room["id"]] = "idle"

    for column, block in zip(st.columns(3), PLAN):
        with column.container(border=True):
            st.subheader(block)
            mine = [r for r in ROOMS if r["block"] == block]
            wasting = [r for r in mine if status[r["id"]] == "waste"]
            excess = sum(results[r["id"]]["waste_kwh"] for r in wasting)
            block_alerts[block] = [(r["name"], results[r["id"]]["waste_kwh"]) for r in wasting]
            st.metric("Avoidable waste", f"{excess:.2f} kWh")
            st.caption(f"About ₹{excess * 8:.0f} per hour")
            st.write(f"{sum(status[r['id']] in ('active', 'protected') for r in mine)} in use, "
                     f"{sum(status[r['id']] == 'idle' for r in mine)} idle, {len(wasting)} wasting, "
                     f"{sum(status[r['id']] == 'unknown' for r in mine)} sensor offline")
            for r in wasting:
                res = results[r["id"]]
                key = f"{r['id']}|{res['actual_kwh']}|{hour}"
                notice("error", f"{r['name']}: wasting {res['waste_kwh']:.2f} kWh")
                if key in st.session_state.log:
                    st.write(f"{st.session_state.log[key]} (simulated)")
                else:
                    yes, no = st.columns(2)
                    if yes.button("Approve", key=f"y{key}"):
                        st.session_state.log[key] = "Approved"
                        st.rerun()
                    if no.button("Reject", key=f"n{key}"):
                        st.session_state.log[key] = "Rejected"
                        st.rerun()

with campus3d:
    st.write("Click any window to open that room. Use Rotate to walk around the blocks.")
    shown = []
    for (_, row), room in zip(table.iterrows(), ROOMS):
        res = results[room["id"]]
        shown.append({**{k: room[k] for k in ("id", "name", "block", "floor", "idx")},
                      "status": status[room["id"]],
                      "people": int(row["People"]) if row["Sensor working"] else None,
                      "expected": res["expected_kwh"],
                      "actual": None if pd.isna(row["Meter kWh"]) else float(row["Meter kWh"]),
                      "waste": res["waste_kwh"], "message": res["message"]})
    components.html(campus_html(shown, night), height=640)

with water:
    washroom = st.selectbox("Washroom", [f"{b} washroom" for b in PLAN])
    leaking = st.toggle("Simulate a leak from 22:00 to 06:00")
    people = [8 if 8 <= h <= 18 else 0 for h in range(24)]
    litres = [p * 15 for p in people]
    if leaking:
        litres = [v + (60 if h >= 22 or h < 6 else 0) for h, v in enumerate(litres)]
    wfile = st.file_uploader("Or upload water meter data (CSV with columns litres, people; one row per hour)")
    if wfile:
        wcsv = pd.read_csv(wfile).dropna()
        litres, people = list(wcsv["litres"]), list(wcsv["people"])
    st.bar_chart(pd.DataFrame({"Hour": range(len(litres)), "Litres": litres}), x="Hour", y="Litres")
    leak = resources.find_leak(litres, people)
    if leak["leak"]:
        notice("error", f"{washroom}: possible leak. Water ran for {len(leak['hours'])} hours in a row "
                 f"with nobody inside ({leak['litres']} litres). Send maintenance to check.")
    else:
        notice("success", f"{washroom}: no continuous drain found.")

with solar:
    st.write("Which roof can best offset its block's always-on load?")
    sun = st.slider("Sunlight yield (kWh per kWp per day, assumed)", 3.0, 5.0, 4.0)
    plans = []
    for block, default_roof in zip(PLAN, (900, 600, 700)):
        roof = st.number_input(f"Free roof area on {block}, m²", 0, 5000, default_roof)
        passive = sum(KINDS[r["kind"]][1] for r in ROOMS if r["block"] == block)
        plan = resources.solar_plan(passive, sun, roof)
        usable = min(plan["kwp"], roof / 10)
        plans.append({"Block": block, "Always-on kWh per day": plan["daily_kwh"],
                      "Panels needed (kWp)": plan["kwp"], "Roof needed m²": plan["area_m2"],
                      "Covered %": plan["coverage_pct"], "Yearly saving ₹": round(usable * sun * 365 * 8)})
    ranked = pd.DataFrame(plans).sort_values("Yearly saving ₹", ascending=False)
    st.dataframe(ranked, hide_index=True)
    notice("success", f"Install first on {ranked.iloc[0]['Block']}: largest yearly saving.")
    st.caption("Estimate only. Panels make nothing at night, so full offset assumes net metering.")

with outlook:
    names = {r["name"]: r for r in ROOMS}
    room = names[st.selectbox("Room", list(names))]
    proxy = KINDS[room["kind"]][0]
    temps, humid, fsource = forecast()
    expected = []
    for h in range(24):
        in_class = room["kind"] != "server" and 9 <= h < 16
        expected.append(brain.predict_expected_kwh({
            "room_name": proxy, "hour": h, "scheduled_class": int(in_class),
            "class_occupancy": 40 if in_class else 0, "campus_occupancy": 900 if 8 <= h <= 18 else 20,
            "temp_c": temps[h], "humidity": humid[h]}))
    st.line_chart(pd.DataFrame({"Hour": range(24), "Expected kWh": expected}), x="Hour", y="Expected kWh")
    st.write(f"Expected total today: {sum(expected):.1f} kWh. Weather: {fsource}.")
    st.caption("Assumes classes of 40 people from 9:00 to 16:00.")

night_flags = []
with nightcheck:
    st.write("Looks at 22:00 to 06:00 and flags rooms that use more than they should for 3 hours or more.")
    with st.container(border=True):
        st.markdown("""**How the night check works**

1. It takes each room's readings from 22:00 to 06:00.
2. The neural network says how much that room should use at each of those hours, using the forecast temperature and a nearly empty campus.
3. If a room uses 0.5 kWh or more above that for 3 hours or more, it is flagged.
4. The safety rules still apply. A room with people inside, a broken sensor or a server room is never suggested for shutdown.

Night waste is the easiest to save because nobody is affected: lights, fans and AC left on after everyone has gone home.""")
    with st.expander("What the columns mean and what is assumed"):
        st.markdown("""
- **Night kWh** is what the room used over the 8 night hours, and **Expected kWh** is what the model says it should have used.
- **Excess kWh** is the part above expected. The ₹ figure uses ₹8 per kWh and the CO2 figure uses 0.82 kg per kWh.
- **Hours over** counts the night hours that were 0.5 kWh or more above expected.
- **What to do** is a suggestion. A person approves it from the Alerts tab or the Block map.
- The sample data has a few rooms left on overnight so you can see it work. To test with your own data, upload a CSV with rows for hours 22 to 23 and 0 to 5 in the sidebar.
- Expected use is an estimate from synthetic training data, so treat small differences with care.""")
    temps, humid, _ = forecast()
    by = {(r.room, r.hour): r for r in data.itertuples()}
    tot_act, tot_exp = [0.0] * 8, [0.0] * 8
    for room in ROOMS:
        proxy = KINDS[room["kind"]][0]
        acts, exps, ppl, unknown = [], [], [], False
        for i, h in enumerate(NIGHT_HOURS):
            rec = by.get((room["name"], h))
            if rec is None:
                continue
            unknown |= bool(pd.isna(rec.people))
            p = 0 if pd.isna(rec.people) else rec.people
            exp = brain.predict_expected_kwh({
                "room_name": proxy, "hour": h, "scheduled_class": int(0 if pd.isna(rec.cls) else rec.cls),
                "class_occupancy": p, "campus_occupancy": 20, "temp_c": temps[h], "humidity": humid[h]})
            acts.append(rec.kwh), exps.append(exp), ppl.append(p)
            tot_act[i] += rec.kwh
            tot_exp[i] += exp
        if not acts:
            continue
        over = [max(0.0, a - e) for a, e in zip(acts, exps)]
        hours_over = sum(o >= brain.WASTE_THRESHOLD_KWH for o in over)
        if hours_over < 3:
            continue
        ok, why = check_safety({"scheduled_class": 0, "has_exam": 0,
                                "class_occupancy": None if unknown else max(ppl),
                                "room_type": proxy if room["kind"] == "server" else "Classroom"})
        action = ("Switch off lights and AC (needs approval)" if ok else
                  "Protected: send an engineer" if room["kind"] == "server" else "; ".join(why))
        night_flags.append({"Room": room["name"], "Block": room["block"], "Night kWh": round(sum(acts), 1),
                            "Expected kWh": round(sum(exps), 1), "Excess kWh": round(sum(over), 1),
                            "Hours over": hours_over, "What to do": action})
    total_excess = sum(f["Excess kWh"] for f in night_flags)
    a, b, c = st.columns(3)
    a.metric("Rooms flagged", len(night_flags))
    b.metric("Excess tonight", f"{total_excess:.1f} kWh")
    b.caption(f"About ₹{total_excess * 8:.0f}")
    c.metric("CO2", f"{total_excess * 0.82:.1f} kg")
    if night_flags:
        st.dataframe(pd.DataFrame(night_flags).sort_values("Excess kWh", ascending=False), hide_index=True)
    else:
        notice("success", "No room is using extra power overnight.")
    st.line_chart(pd.DataFrame({"Hour (24 = midnight)": [h if h >= 22 else h + 24 for h in NIGHT_HOURS],
                                "Actual kWh": tot_act, "Expected kWh": tot_exp}),
                  x="Hour (24 = midnight)", y=["Actual kWh", "Expected kWh"])
    st.caption("Expected use comes from the neural network with today's forecast. People present at night count as normal use.")

with alerts:
    st.write(f"Messages for {contact or 'your contact'}. Add an email or WhatsApp number in the sidebar to get send links.")
    pending = []
    for block, items in block_alerts.items():
        if items:
            total = sum(w for _, w in items)
            pending.append((f"day-{block}-{hour}", f"Wasting power in {block}",
                            [f"{n}: {w:.2f} kWh above expected" for n, w in items]
                            + [f"Total {total:.2f} kWh, about ₹{total * 8:.0f} per hour"]))
    for block in PLAN:
        mine = [f for f in night_flags if f["Block"] == block]
        if mine:
            pending.append((f"night-{block}", f"Left on overnight in {block}",
                            [f"{f['Room']}: {f['Excess kWh']} kWh extra over {f['Hours over']} hours, {f['What to do']}" for f in mine]))
    if leak["leak"]:
        pending.append((f"leak-{washroom}", f"Possible water leak: {washroom}",
                        [f"Water flowed for {len(leak['hours'])} hours with nobody inside", f"About {leak['litres']} litres",
                         "Please send maintenance to check"]))
    if not pending:
        notice("success", "Nothing needs attention right now.")
    for key, title, lines in pending:
        msg = f"Smart Campus alert\n{title}\n" + "\n".join(lines) + "\nPlease check and approve any switch-off."
        with st.container(border=True):
            st.subheader(title)
            st.code(msg, language=None)
            links = []
            if email:
                links.append(f"[Email {contact}](mailto:{email}?subject={quote(title)}&body={quote(msg)})")
            if phone:
                links.append(f"[WhatsApp {contact}](https://wa.me/{phone}?text={quote(msg)})")
            if links:
                st.markdown("  |  ".join(links))
            if st.button("Mark as sent", key=f"sent-{key}"):
                st.session_state.alerts.append({"To": contact, "Alert": title})
                st.rerun()
    if st.session_state.alerts:
        st.subheader("Sent this session")
        st.dataframe(pd.DataFrame(st.session_state.alerts), hide_index=True)
    st.caption("This prototype prepares the message and opens your email or WhatsApp. A live version would send it automatically.")

with roadmap:
    wasting_ids = [i for i, s in status.items() if s == "waste"]
    total_waste = sum(results[i]["waste_kwh"] for i in wasting_ids)
    protected = sum(s in ("protected", "unknown") for s in status.values())
    steps = {
        "1. Measure": ("Done", "Timetable, room occupancy, campus occupancy, meter readings and weather come in. Upload your own CSV from the sidebar."),
        "2. Predict": ("Done", "A local neural network works out how much power each room should use right now."),
        "3. Detect": ("Live", f"Actual minus expected shows {total_waste:.2f} kWh of avoidable use this hour in {len(wasting_ids)} rooms. {len(night_flags)} rooms are flagged overnight."),
        "4. Protect": ("Live", f"Fixed rules shield classes, exams, occupied rooms and server rooms. {protected} rooms are protected or unreadable now."),
        "5. Approve and alert": ("Live", f"A person is alerted and approves every shutdown. {len(st.session_state.log)} decisions and {len(st.session_state.alerts)} alerts this session."),
        "6. Save": ("Live", f"Avoidable use this hour costs ₹{total_waste * 8:.0f} and releases {total_waste * 0.82:.2f} kg of CO2."),
        "7. Scale": ("Planned", "Connect real meters and water sensors, send alerts automatically, add solar on the best roof, then extend to more campuses."),
    }
    step = st.radio("Roadmap", list(steps), horizontal=True, label_visibility="collapsed")
    with st.container(border=True):
        st.subheader(f"{step}  ({steps[step][0]})")
        st.write(steps[step][1])
    st.progress((list(steps).index(step) + 1) / len(steps))
    st.subheader("Resource status")
    e, w, s_col, c = st.columns(4)
    with e.container(border=True):
        st.write("Electricity")
        st.metric("Used now", f"{table['Meter kWh'].sum():.1f} kWh")
        st.write("Waste found" if total_waste else "On track")
    with w.container(border=True):
        st.write("Water")
        st.metric("Used today", f"{sum(litres)} L")
        st.write("Possible leak" if leak["leak"] else "No leak found")
    with s_col.container(border=True):
        st.write("Solar")
        st.metric("Best roof covers", f"{ranked.iloc[0]['Covered %']}%")
        st.write(ranked.iloc[0]["Block"])
    with c.container(border=True):
        st.write("CO2")
        st.metric("Avoidable now", f"{total_waste * 0.82:.2f} kg")
        st.write("Per hour of this waste")

with howto:
    st.write("How one reading travels through the system. Click a box, or walk through the main path.")
    components.html(flowchart_html(night), height=860)


