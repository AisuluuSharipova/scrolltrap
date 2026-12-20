# Speaker notes — ScrollTrap defence

One short script per slide (same text as the notes in the online deck). Split the slides between both members.

## 1. ScrollTrap

Hello, we are Aisuluu Sharipova and Roza Karimova from group Comse-23. Our project is ScrollTrap. We wanted to know what makes students addicted to social media, and whether we can recognise a student at high risk from information we know before addiction is measured. We use 704 students from 110 countries and World Bank data for 217 countries. In the next ten minutes: the problem, our data, how we built it, what we found, and how we checked our results for leakage. At the end we show the dashboard live.

## 2. Students open an app “for a minute” — and lose hours

The problem is simple: students open social media “for a minute” and lose hours, sleep less, and their studies suffer. We asked three questions. One: can we recognise a high-risk student, meaning an addiction score of 7 or more, from things we know before addiction is measured? Two: are there natural groups of students by behaviour? Three: does the country matter? Questions one and two are our two mining tasks: classification and clustering.

## 3. Two real sources, two formats, linked by country

We use two real sources in two formats. The first is a CSV survey of 705 students from 110 countries, with daily hours, sleep, platform, mental health and the target, the addiction score from 1 to 10. The second is the World Bank API in JSON: four indicators for 217 countries over ten years. The notebook downloads them if they are missing and never changes the raw files. The two sources are linked by country. The original Kaggle page became private, so we compared two public copies and they are exactly the same file. We first planned another dataset, Time-Wasters, but it turned out to be synthetic, so we replaced it with the World Bank.

## 4. One notebook to analyse, one app to show

All the analysis is in one notebook, analysis.ipynb, which runs with Run All in Jupyter or in Google Colab. Section two loads the CSV and the World Bank JSON. Sections three and four clean both sources and connect them. Section five builds the SQLite database. Sections six and seven ask nine questions in SQL and draw eight charts. Sections eight and nine are the two mining tasks. The notebook saves the database, the models and all numbers, and the Streamlit dashboard only reads those files.

## 5. Most of the work: making two sources fit together

Cleaning was most of the work, and every step goes to a cleaning log. In the World Bank list, 79 rows are groups like “World”, not countries, so we removed them. 143 students had country names spelled differently, like USA, so a dictionary maps them to the World Bank names. We found one duplicate student: the same answers with another ID. A copy could land in both training and test, so we removed it, which leaves 704 students. More than 100 phone subscriptions per 100 people is normal, but Fiji 2024 with 574, after 361 a year before, is impossible, so we removed that one value; Macao with 416 is real and stays. Missing values are dropped, never invented.

## 6. One SQLite database, joined through countries

Everything is stored in one SQLite database. The table countries is the bridge: students point to it, and so does the World Bank time series in country_indicators, one row per country, indicator and year. Platforms and students hold the survey, and student_segments stores the clustering result back in the database. Two views give the latest year per country, and one row per country with all four indicators. Why SQLite: about 9,700 rows, one file, no server, and it still has foreign keys, CHECK rules, views and window functions. After loading there are zero foreign-key problems.

## 7. More scrolling, less sleep, more addiction

This is query Q3 from our SQL file. We grouped students by daily hours. The average addiction score climbs from 3.9 for under three hours to 8.5 for seven hours or more, and sleep falls from 8.2 to 5.1 hours. By platform, Snapchat, WhatsApp and TikTok users have the highest scores. Hours and sleep turned out to be the strongest signals in the models as well.

## 8. Richer countries, less addicted students

Joining both sources gave a surprise. For the 24 countries with at least ten students, countries with more phones, more internet and more money have a lower average addiction score. We use Spearman correlation, which only looks at the order, so one very rich country cannot pull the result. Only the mobile phone link, rho minus 0.57 with p equal to 0.004, is clearly not chance; the others are uncertain with only 24 countries. By income group it is the same picture: 7.27 in lower-middle income countries, 6.09 in high income. This is about countries, not about any one person.

## 9. Daily time spots high-risk students: F1 0.90

Task one is classification: is a student high risk? We split first, 80 to 20, and the test part is used only once. We compare against two baselines: always saying high risk gives F1 0.735, and one simple rule, daily hours at least 4.5, gives 0.855. The final model is Logistic Regression on honest features, chosen by cross-validation on the training part, not by the test: F1 0.898 and ROC-AUC 0.956. It beats both baselines. Permutation importance shows that daily hours carry almost everything: shuffling that column drops F1 by 0.26. On the test set the model makes 10 false alarms and misses 7 high-risk students.

## 10. An almost perfect 0.994 was a warning

Our first leakage check. When we added mental health, conflicts and “affects my studies”, F1 jumped from 0.898 to 0.994. That looks great, but these columns move almost exactly with the target: minus 0.95, plus 0.93, plus 0.87. They are results of addiction, answered in the same survey, so the model would predict addiction from its own symptoms, like predicting a fever from the thermometer. It could never warn anyone early. So they are only a comparison, never in the final model. Sleep can be a cause or a result, so we tested it separately and kept it out too.

## 11. Country data made Random Forest memorise countries

The second check is about countries. All students of one country get the same four World Bank numbers, so the numbers work like a name tag of the country. With a random split, students of one country are in training and in checking, and the model can simply remember the country. So we compared a random split with a split by country, where a whole country is either in training or in checking. Random Forest with World Bank data looks like a big win, 0.955, but for countries it has never seen it falls to 0.857, no better than without country data. It was memorising countries. Logistic Regression keeps a small real gain, but it describes countries, not people, so the final model uses no country data. We also checked twins: six test students have an identical twin in training, and without them F1 is 0.906.

## 12. Three groups by hours and sleep — without looking at addiction

Task two is clustering with K-Means. We use behaviour only: daily hours and sleep. We do not use the score, and not mental health or conflicts either, because in task one we showed they are results of addiction; with them the groups would be built from almost the score itself. Silhouette is highest at k equals 2, but we chose three groups because the middle one is the useful one for early warning. Random groups score about zero; shuffled data scores 0.36, a bit lower than our 0.41. So honestly, the groups are cuts along one strong trend, more hours and less sleep, not separate islands. But they are useful: the score, which K-Means never saw, rises from group to group, and the share of high-risk students goes from 15 to 62 to 100 percent. The groups are stable over ten random seeds.

## 13. The dashboard: try it on yourself

Now the live demo of the Streamlit dashboard. It does not analyse anything; it reads the database and models the notebook saved. On the Overview we see that after five hours a day almost every student is high-risk. On Am I at risk we fill in the form, for example two, five and eight hours, and the chance goes from 0 to 77 to 100 percent, and we see the closest group. Then the segments, the countries map, the SQL explorer, where nothing can change the database, and the models page with all leakage checks.

## 14. What we can’t claim

We want to be honest about the limits. The student survey looks simplified: the score follows hours almost in a straight line, so our methods are valid, but the findings are not facts about real students. Sleep could be a cause or a result, so even though it would raise F1 to 0.908, it is not in the final model. Only 24 countries have ten or more students, so country results are correlation, not cause. And we made mistakes on the way, all in our AI log: a synthetic first dataset, clustering at first on mental health and conflicts, which are symptoms, and an SQL query without ORDER BY, which made the train/test split different between computers.

## 15. Three things we learned

To sum up. Daily time on social media is the strongest honest predictor: F1 0.90, clearly above both baselines. Behaviour alone splits students into three groups, and the share of high-risk students rises from 15 to 100 percent. And the most important lesson for us: the most impressive scores, 0.994 with symptom columns and 0.955 with country data, were leakage, and only careful checks showed it. Thank you, we are happy to answer your questions.

