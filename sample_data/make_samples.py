"""Generate demo feedback files: python3 make_samples.py   (writes CSV / JSON / TXT here; XLSX via LibreOffice if available)."""
import csv, json, random, datetime as dt

rnd = random.Random(7)

TELECOM = {
 "network": (18, [
   "No signal at my home since last week, calls and data both fail indoors.",
   "The network is very poor in our area, I get no coverage on the 3rd floor.",
   "Signal drops to zero every evening near the market. Network issue is not being fixed.",
   "Tower near my office seems down again, no network all morning."]),
 "calls": (10, [
   "Calls keep dropping in the middle of conversations, voice is breaking all the time.",
   "I cannot hear the other person half the time, call quality is terrible.",
   "Dropped calls three times today while talking to a client, very unprofessional.",
   "VoLTE calls get cut off after 2 minutes every time."]),
 "speed": (15, [
   "Internet speed is very slow after 7 pm, videos keep buffering.",
   "4G data is crawling, I barely get 1 mbps even though I pay for the unlimited pack.",
   "Speed drops badly after the daily limit, fair usage policy was never explained.",
   "Data speed was good last month but now it is extremely slow and laggy."]),
 "billing": (14, [
   "Hidden charges appeared on my postpaid bill again, nobody explained the extra amount.",
   "I was charged twice for the same plan this month. Please refund the double charge.",
   "Bill amount is much higher than my plan, wrong bill and no explanation.",
   "Roaming charges were added even though I never left the city."]),
 "support": (12, [
   "I called customer care four times, nobody solved my problem and no one called back.",
   "Support agent was rude and kept me on hold for 40 minutes.",
   "Raised a complaint two weeks ago and still no response from customer service.",
   "Chat support just sends copy paste answers and closes my ticket without fixing anything."]),
 "recharge": (9, [
   "I recharged 399 but the pack was not activated and the balance got deducted.",
   "Plan validity was reduced without any notice, this is misleading.",
   "Recharge failed but the money was deducted, still not refunded after 5 days.",
   "My data pack expired early and the benefits were not credited."]),
 "broadband": (7, [
   "Broadband has been down for three days and the technician did not come.",
   "Router keeps disconnecting every hour, engineer visits did not help.",
   "Fibre installation was delayed by two weeks and nobody informed me.",
   "No internet since morning, the line is down and support only gives a ticket number."]),
 "sim": (4, [
   "My new SIM is still not activated after 4 days, KYC pending with no update.",
   "SIM got blocked suddenly and the store keeps asking for the same documents again.",
   "Porting request is taking forever and I get no information about the status."]),
 "spam": (3, [
   "Too many promotional calls and SMS every day even though DND is on.",
   "Spam calls from your marketing team at night, this is harassment."]),
 "offers": (2, [
   "The cashback offer was not applied to my recharge even though I qualified.",
   "Offer expired the day before it was advertised to end."]),
}
CHURN = [" I am thinking of switching to another provider.", " If this continues I will port out.", " This is the last straw, I will cancel my connection.",
         " Considering a competitor now, fed up with this.", ""]
POSITIVE = [
   "Network coverage is excellent and the 5G speed is great, very satisfied.",
   "Customer care resolved my billing issue in minutes, the agent was polite and helpful.",
   "Smooth recharge process and the plan is affordable, good value for money.",
   "The app is easy to use and I get instant alerts, highly recommend.",
   "Fibre installation was quick and the technician was professional.",
   "Calls are clear and the signal is stable even indoors, happy with the service.",
   "Great offers on the new plan, I saved a lot this month.",
   "Support team replied within an hour and fixed my SIM problem, thank you so much."]
NEUTRAL = [
   "How can I check my current plan validity?", "I would like to change my billing address.",
   "Please tell me how to activate international roaming.", "What is the process to upgrade my broadband plan?",
   "Need an invoice copy for last month.", "Can I get a new SIM for my second number?"]
REGIONS = ["North", "South", "East", "West", "Central"]
PLANS = ["Prepaid", "Postpaid", "Broadband", "Enterprise"]
CHANNELS = ["App", "Call Centre", "Email", "Social Media", "Store", "Website"]

def telecom_rows(n=600):
    today = dt.date(2026, 12, 10)
    cats = list(TELECOM); weights = [TELECOM[c][0] for c in cats]
    rows = []
    for i in range(n):
        day = today - dt.timedelta(days=rnd.randint(0, 119))
        recent = (today - day).days < 30
        region, plan, channel = rnd.choice(REGIONS), rnd.choice(PLANS), rnd.choice(CHANNELS)
        r = rnd.random()
        if r < 0.58:  # negative
            w = list(weights)
            if region == "East": w[cats.index("network")] *= 2.2
            if plan == "Prepaid": w[cats.index("recharge")] *= 2.5
            if plan == "Broadband": w[cats.index("broadband")] *= 6
            if recent: w[cats.index("speed")] *= 2.0
            cat = rnd.choices(cats, weights=w)[0]
            text = rnd.choice(TELECOM[cat][1]) + (rnd.choice(CHURN) if rnd.random() < 0.28 else "")
            rating = rnd.choice([1, 1, 1, 2, 2, 3])
        elif r < 0.84:
            text, rating = rnd.choice(POSITIVE), rnd.choice([4, 5, 5, 5, 4])
        else:
            text, rating = rnd.choice(NEUTRAL), rnd.choice([3, 3, 4])
        rows.append({"Date": day.strftime("%d/%m/%Y"), "Customer ID": f"C{1000 + rnd.randint(0, 420)}", "Region": region,
                     "Plan": plan, "Channel": channel, "Rating": rating, "Feedback": text})
    return sorted(rows, key=lambda r: dt.datetime.strptime(r["Date"], "%d/%m/%Y"))

RETAIL = {
 "delivery": ["Order arrived 9 days late and tracking never updated.", "Delivery partner kept rescheduling, parcel not delivered after a week."],
 "damaged": ["Received a broken item, the box was torn and the product leaking.", "Wrong size delivered and the packaging was damaged."],
 "refund": ["Return was picked up two weeks ago and the refund is still pending.", "Refund not received, support keeps asking me to wait."],
 "payment": ["Payment failed but amount deducted, order not created.", "Coupon not working at checkout and the app crashed twice."],
 "fake": ["Product is not as described, looks like a fake and not original."],
 "support": ["Customer service never replied to my emails about the missing item."],
}
RETAIL_POS = ["Fast delivery and the quality is excellent, will buy again.", "Great value for money, packaging was neat and the product works perfectly.",
              "Easy checkout and quick refund, very satisfied.", "Love the product, exactly as described."]
def retail_rows(n=250):
    today = dt.date(2026, 12, 10); rows = []
    for i in range(n):
        day = today - dt.timedelta(days=rnd.randint(0, 89)); cat = rnd.choice(["Electronics", "Fashion", "Home", "Beauty", "Grocery"])
        if rnd.random() < 0.55:
            text = rnd.choice(rnd.choice(list(RETAIL.values()))); stars = rnd.choice([1, 1, 2, 2, 3])
            if rnd.random() < 0.2: text += " I will never order from here again."
        else:
            text, stars = rnd.choice(RETAIL_POS), rnd.choice([4, 5, 5])
        rows.append({"Review Date": day.isoformat(), "Order ID": f"ORD{50000 + i}", "Category": cat, "Stars": stars, "Review": text})
    return sorted(rows, key=lambda r: r["Review Date"])

if __name__ == "__main__":
    t = telecom_rows()
    with open("telecom_feedback.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(t[0])); w.writeheader(); w.writerows(t)
    json.dump([{**r, "Rating": r["Rating"]} for r in t], open("telecom_feedback.json", "w"), indent=1)
    open("telecom_feedback.txt", "w").write("\n".join(r["Feedback"] for r in t[:300]) + "\n")
    rt = retail_rows()
    with open("ecommerce_reviews.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rt[0])); w.writeheader(); w.writerows(rt)
    print("written:", len(t), "telecom rows,", len(rt), "retail rows")
