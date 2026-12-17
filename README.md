# Academic Tracker

**Try it online:** https://acadamic-tracker-f4ecgork5wiykkzttqkmgu.streamlit.app ([العربية](https://acadamic-tracker-f4ecgork5wiykkzttqkmgu.streamlit.app/?lang=ar))

A Streamlit app for students: save your courses, work out the final exam mark you need, and calculate your cumulative GPA.

![Course list](screenshots/courses.png)

## Run it

```
pip install -r requirements.txt
streamlit run myapp.py
```

## What it does

- **Setup Courses:** add courses with their midterm, classwork and final marks.
- **Target Analyzer:** enter your marks and a goal grade to see what you need in the final.
- **GPA Converter:** turns a term GPA into a letter grade.
- **Cumulative GPA:** adds the current term to your earlier hours.

Grade limits follow the Delta University scale written in `myapp.py` (`DELTA_THRESHOLDS`). Check them against your faculty's current rules.

## Your data

On your own computer, everything is saved in `tracker_data.json` next to the app, so it is still there after a reload. The file is not uploaded to GitHub. Use **Backup** to download a copy or restore one.

On Streamlit Cloud nothing is written to the server, so visitors never see each other's data. There, each visitor's data lasts until the tab is closed, and a backup file brings it back.

Made by Hanan Dahi, AI student at Delta University.
