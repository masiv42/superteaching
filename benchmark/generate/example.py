"""Creates examples/statistics-course, the invented course people can try the plugin on. The practice course of the tests in English.

  python benchmark/generate/example.py       needs reportlab, run twice it writes the same files

Two rules differ from what is usual: the variance always divides by n (lecture-3.pdf, page 3) and z is 2 for 95 % (lecture-7.pdf, page 4).
"""
from behaviour import pdf

FOLDER, COURSE = "../../../examples/statistics-course/", "Statistics 1"
LECTURES = [
    ("Basic terms", """Variable: A property we study, for example age.
Unit: The person or thing that has the property.
Population: All units we want to know something about.
Sample: The part we actually ask or measure.
Scale: Nominal only knows equal or not. Ordinal knows an order. Metric knows distances."""),
    ("Location", """Mean: The sum of all values divided by their number.
Median: The middle value of the sorted list. | With an even number we take the middle of the two middle values.
Mode: The value that occurs most often.
Outlier: A value far away from the others. | The mean reacts strongly to it, the median hardly at all."""),
    ("Spread", """Range: Largest value minus smallest value.
Variance: The mean squared distance from the mean. | Variance = sum of (value - mean)² / n | In this course we always divide by n, for samples too. | We do not use the formula with n - 1, not in the exam either.
Standard deviation: The square root of the variance. It has the same unit as the values.
Coefficient of variation: Standard deviation divided by the mean. It compares lists of different size."""),
    ("Relationships", """Covariance: The mean of the products of the distances of x and y.
Correlation: Covariance divided by both standard deviations. It lies between -1 and 1.
Regression line: y = a + b × x with b = covariance / variance of x and a = mean of y - b × mean of x.
Coefficient of determination: The square of the correlation. It shows how much of the spread the line explains."""),
    ("Probability", """Laplace: Favourable cases divided by possible cases, if all are equally likely.
Conditional probability: P(A given B) = P(A and B) / P(B).
Independence: P(A and B) = P(A) × P(B).
Bayes' theorem: P(A given B) = P(B given A) × P(A) / P(B). | We always draw a tree first."""),
    ("Distributions", """Binomial distribution: The number of hits in n independent tries with the same probability p.
Expected value: For the binomial distribution n × p.
Normal distribution: A bell curve with a mean and a standard deviation.
Standardising: z = (value - mean) / standard deviation. Then we look it up in the table."""),
    ("Estimation", """Point estimate: The mean of the sample estimates the mean of the population.
Standard error: Standard deviation divided by the square root of n.
Confidence interval: Mean ± z × standard error. | In this course we use z = 2 for 95 %.
Sample size: n = (z × s / e)², where e is half the width of the interval. Always round up."""),
]
SHEETS = [
    ["Exercise 1 (4 marks): Name the scale of postcode, school grade and height.", "Exercise 2 (4 marks): A university asks 200 of its 6,500 students about the canteen. Name the population, the sample and the units."],
    ["Exercise 1 (4 marks): Seven parcels weigh 3, 8, 4, 4, 6, 9 and 1 kg. Find mean, median and mode.", "Exercise 2 (4 marks): Five salaries are €2,100, €2,300, €2,400, €2,500 and €9,200. Which measure of location describes them better? Give a reason."],
    ["Exercise 1 (3 marks): 14, 9, 17, 12, 11 and 15 customers came on six days. Find the range.", "Exercise 2 (6 marks): Five customers wait 5, 7, 8, 9 and 11 minutes. Calculate the variance of the waiting time.",
     "Exercise 3 (8 marks): Two machines fill bottles. Machine A: 498, 502, 500, 500 ml. Machine B: 494, 506, 500, 500 ml. Which one works more evenly? Use the standard deviation."],
    ["Exercise 1 (8 marks): Advertising in thousand €: 1, 2, 3, 4. Sales in thousand €: 12, 15, 21, 24. Find the regression line.", "Exercise 2 (4 marks): A correlation is 0.9. What percentage of the spread does the line explain?"],
    ["Exercise 1 (4 marks): An urn holds 3 red and 7 blue balls. Two are drawn without putting them back. How likely are two red ones?", "Exercise 2 (8 marks): A test finds 95 % of the faulty parts but also reports 4 % of the good ones. 2 % of the parts are faulty. The test reports a part. How likely is it to be faulty?"],
    ["Exercise 1 (5 marks): 20 % of all orders are returned. How likely are exactly 2 returns out of 5 orders?", "Exercise 2 (5 marks): Fill volumes are normally distributed with mean 500 ml and standard deviation 4 ml. Which z value belongs to 506 ml?"],
    ["Exercise 1 (8 marks): 100 customers spend €52 on average, the standard deviation is €10. Find the 95 % confidence interval.", "Exercise 2 (6 marks): The interval of exercise 1 should reach only €1 up and down. How many customers do you have to ask?"],
]
EXAMS = {
    2023: ("Delivery times in days: 2, 4, 4, 6, 9", "x: 1, 2, 3 and y: 5, 9, 10", ("A bank checks transfers for fraud.", "99 % of the fraudulent and 5 % of the normal transfers raise an alarm. 1 % of all transfers are fraud."),
           ("64 households use 3,200 kWh of electricity on average, the standard deviation is 480 kWh.", "The interval should reach at most 60 kWh up and down.")),
    2024: ("Delays in minutes: 1, 3, 3, 5, 13", "x: 2, 4, 6 and y: 7, 8, 15", ("A filter sorts out spam.", "It finds 90 % of the spam and takes 2 % of the normal mails for spam. 40 % of all mails are spam."),
           ("225 students study 14 hours a week on average, the standard deviation is 6 hours.", "The interval should reach at most 0.5 hours up and down.")),
    2025: ("Failures per week: 0, 2, 3, 3, 7", "x: 1, 3, 5 and y: 20, 14, 11", ("A clinic tests for a disease.", "The test is positive for 80 % of the ill and 10 % of the healthy. 5 % of the people tested are ill."),
           ("400 passengers wait 7.5 minutes on average, the standard deviation is 3 minutes.", "The interval should reach at most 0.2 minutes up and down.")),
}


def main():
    for i, ((topic, terms), exercises) in enumerate(zip(LECTURES, SHEETS), 1):
        slides = [tuple(line.split(": ", 1)) for line in terms.split("\n")]
        pdf(FOLDER + "lecture-%d.pdf" % i, [(COURSE, ["Lecture %d: %s" % (i, topic)])] + [(title, text.split(" | ")) for title, text in slides], folien=True)
        pdf(FOLDER + "sheet-%d.pdf" % i, [("%s, sheet %d" % (COURSE, i), ["Topic: " + topic, ""] + exercises)])
    for year, (values, pairs, (case, figures), (sample, goal)) in EXAMS.items():
        pdf(FOLDER + "exam-%d.pdf" % year, [
            ("%s, exam %d" % (COURSE, year), ["90 minutes, 90 marks. Allowed: calculator, formula sheet.", "", "Task 1: Location and spread (15 marks)", values + ".", "a) Find mean and median. (5 marks)", "b) Calculate variance and standard deviation. (10 marks)", "",
                                              "Task 2: Regression (15 marks)", pairs + ".", "a) Find the regression line. (12 marks)", "b) Which value belongs to x = 10? (3 marks)", "",
                                              "Task 3: Bayes' theorem (20 marks)", case, figures, "a) Draw the tree. (8 marks)", "b) The test reports a case. How likely is it real? (12 marks)"]),
            ("Exam %d, page 2" % year, ["Task 4: Confidence interval and sample size (40 marks)", sample, "a) Calculate the standard error. (8 marks)", "b) Find the 95 % confidence interval. (14 marks)", "c) " + goal + " How large must the sample be? (12 marks)",
                                        "d) What happens to the interval if the sample is four times as large? Give a reason. (6 marks)"])])


if __name__ == "__main__":
    main()
