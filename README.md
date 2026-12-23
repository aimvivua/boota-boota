# Boota Boota

A private study, teaching and leisure app. It opens with a password.

- `index.html` is the whole app, encrypted.
- `data/news.json` holds biology, exam and wildlife headlines. The workflow in `.github/workflows/news.yml` refreshes it five times a day.
- `data/gazette.json` holds general headlines for the comic newspaper, refreshed by the same workflow.
- `data/notices.json` is for checked updates. Add one like this, newest first, and change `updated`:

```json
{"updated":"2027-01-10T09:00:00Z","items":[
  {"t":"Short title","w":"January 2027","d":"What changed, in two lines.","u":"https://official-source"}
]}
```

To refresh the news by hand, open Actions, choose "Collect biology news" and press Run workflow.

## What's inside, briefly

- GATE 2027: the EY paper and the XL paper (XL0 Chemistry, XL2 Botany, XL4 Zoology) plus General Aptitude, topic by topic from the official IIT Madras syllabus PDFs, with MCQ, MSQ and NAT practice marked the GATE way, a timed mock with a question palette, a number lab and a day-by-day plan.
- The craft of teaching: notes on how to teach, each with the research behind it and a Biology example, and classroom tools (5E lesson builder, exit tickets, hinge questions, a think-pair-share timer, misconceptions to name aloud, a teaching diary).
