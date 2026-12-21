from render import build

# POST 1: AI / tech
ai = [
    [("big", "48 HRS"), ("h1", "5 researchers. *100+ security holes* nobody knew existed.")],
    [("h2", "That's what happened when Google let a few testers loose on its new AI, *Gemini Titanium.*"),
     ("body", "Its one job: find the weak spots in software before hackers do.")],
    [("small", "IN GOOGLE'S OWN TESTS"),
     ("big", "140"),
     ("h2", "unknown flaws found in Chromium."),
     ("body", "That's the code Chrome is built on. The browser you're probably using right now.")],
    [("h1", "The catch? *You can't use it.*"),
     ("body", "Google is only giving access to vetted security teams and governments. No public release planned.")],
    [("h2", "Why? An AI that's brilliant at finding the holes is also *brilliant at breaking in.*"),
     ("small", "Google hasn't published the list of flaws yet. They're going through responsible disclosure so they can be fixed first.")],
    [("h1", "Lock it away, or *give everyone the key?*"),
     ("body", "Comment LOCK if Google's right to keep it private, or OPEN if everyone should get it.")],
]

# POST 2: investing
inv = [
    [("h1", "Everyone's calling this a *Santa rally.*"),
     ("h2", "Technically, Santa hasn't even turned up yet.")],
    [("small", "MONDAY 21 DECEMBER"),
     ("h2", "The S&P 500 rose *0.7%* to 7,349."),
     ("body", "That's 4 up days in a row, its longest winning run since it hit a record high in early October.")],
    [("h2", "How fast the mood flipped:"),
     ("gap", 20),
     ("bars", [("Last week", 12, (255, 92, 92), "nearly 12% below"), ("Now", 6, (212, 255, 58), "within 6%")]),
     ("small", "How far the S&P 500 was from its all-time high.")],
    [("small", "THE ACTUAL DEFINITION"),
     ("h2", "A 'Santa Claus rally' = the *last 5 trading days* of the year plus the *first 2* of the next."),
     ("body", "This year that's Thursday 24 December to Tuesday 5 January. So the real test hasn't started.")],
    [("small", "MEANWHILE"),
     ("h1", "General Motors just joined the *Nasdaq 100.*"),
     ("body", "A car company founded in 1908, now sitting in the index everyone thinks of as 'tech'.")],
    [("h1", "Does Santa show up this year, or do we get *coal?*"),
     ("body", "Comment SANTA or COAL."),
     ("gap", 30),
     ("small", "Not financial advice. For information only.")],
]

# POST 3: engagement
eng = [
    [("h1", "4 AI dilemmas. *Your answers say a lot about you.*"),
     ("body", "Pick A or B for each. No sitting on the fence.")],
    [("small", "DILEMMA 1"),
     ("split", ("AI writes every text you send. Forever.",
                "You can never use autocorrect again."))],
    [("small", "DILEMMA 2"),
     ("split", ("A free AI assistant that reads all your messages.",
                "Pay £20 a month for one that reads nothing."))],
    [("small", "DILEMMA 3"),
     ("split", ("Your boss uses AI to check all your work.",
                "Your boss uses AI to decide your pay rise."))],
    [("small", "DILEMMA 4"),
     ("split", ("Find out the exact year AI could do your job.",
                "Never find out."))],
    [("h1", "Drop your answers in the comments."),
     ("body", "Like this: *A B B A*"),
     ("body", "Then send this to the mate who'd answer completely differently.")],
]

build("1_ai_tech", ai, "AI · TECH · MONEY")
build("2_investing", inv, "AI · TECH · MONEY")
build("3_engagement", eng, "AI · TECH · MONEY")
print("done")
