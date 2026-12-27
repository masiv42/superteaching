# An invented statistics course

`statistics-course/` holds seven lectures, seven exercise sheets and three past papers. All of it is made up. The lecturer has two rules of his own:

| Rule of this course | Where | Most textbooks |
|---|---|---|
| For the variance always divide by n, for samples too | `lecture-3.pdf`, page 3 | n − 1 for samples |
| z = 2 for a 95 % interval | `lecture-7.pdf`, page 4 | z = 1.96 |

## Try it

```bash
cd examples/statistics-course
STUDY_PROGRESS=/tmp/try.json claude --plugin-dir ../../plugins/superteaching
```

`--plugin-dir` loads the plugin from this folder for one session. You don't need it if superteaching is installed. `STUDY_PROGRESS` keeps the trial out of your real study memory. Drop it later.

**The rule of the course**

> what's the variance of 5, 7, 8, 9 and 11?

With the plugin: 4, and the page that says so. Without it you usually get both, 4 and 5, and have to know which one your exam wants.

> 100 customers spend €52 on average, standard deviation €10. 95 % confidence interval?

With the plugin: from €50 to €54, because this course takes z = 2.

**Planning**

> my exam is on 22 January, make me a study plan and show me the page

**Remembering**

> let's practise sheet 3, start with exercise 2

Answer `variance is 5`, close Claude, start it again the same way and ask `what did I get wrong last time?`

What comes back tomorrow can be seen today, if you give Claude tomorrow's date:

```bash
STUDY_TODAY=$(python3 -c 'import datetime as d; print(d.date.today() + d.timedelta(1))') STUDY_PROGRESS=/tmp/try.json claude --plugin-dir ../../plugins/superteaching
```

> what should I study today?

---

Der Kurs ist auf Englisch, fragen kannst du auf Deutsch. The files are made by [benchmark/generate/example.py](../benchmark/generate/example.py).
