# Week 8: Manufacturing line productivity and downtime — speaker notes

## 1. Where a bottling line loses its time

This is the Week 8 Data Science project: a statistical look at a soda bottling line. The question is simple: how much time does the line lose, why, and does it depend on who runs it or what they run? The short answer: it runs at 64% efficiency, three causes account for most of the loss, and the data shows no detectable difference between operators once you account for what they ran, but it is too small to prove they are equal.

## 2. How much time does the line lose, why, and does it depend on who runs it?

The data is small: 38 batches over six days on one line. Keep that in mind for everything that follows. Every result describes this week of production, not long-term performance. The brief asked six questions; the rest of the deck answers them in order.

## 3. Four problems were fixed before any analysis

These are the four things that would have produced wrong numbers if ignored. The midnight batch is the one the brief warned about: Excel even stored its end time as a date in 1900, which is how Excel writes a time past 24:00. Every join was also checked so that a duplicated key would stop the analysis.

## 4. Q1 · Line efficiency

Efficiency is total minimum time divided by total actual time, as the brief defines it. That weights long batches more, which is right because they cost more. For every hour the line ran, about 38 minutes were needed and 22 were lost. Three batches had no downtime and ran in exactly their minimum time, so the minimum is achievable.

## 5. Every excess minute is explained by recorded downtime

The brief warned that recorded downtime and excess time might not match. Here they match to the minute in every batch. That answers the question about blank cells, and it tells us downtime is inside the elapsed time. But real lines rarely log downtime this precisely, so the most likely explanation is that someone allocated each batch’s lost time to causes afterwards. The totals are reliable; which cause got which minutes is a human judgement.

## 6. Only three batches hit their minimum time

Each bar is one batch, in the order the line ran them: grey is the minimum time the product needs, the coloured part is the excess, coloured by operator. Three batches have no coloured part at all. The tall bars on the right are the 2 L Cola batches, which have a 98-minute minimum instead of 60. The longest, batch 422147, ran 205 minutes, 107 over its minimum: machine adjustment, machine failure and an inventory shortage.

## 7. Three causes account for 58% of downtime

Two rankings matter: total minutes, which is what costs the most, and frequency, which matters for prevention. Machine adjustment tops both. It takes five factors to reach 80% of downtime, so no single fix solves the problem. Emergency stop never occurred. Note that machine adjustment is classified by the company as operator error, which matters later.

## 8. Each product has its own main cause

Read across a row to see where a cause strikes, and down a column to see what troubles a product. The 60-minute batch change on OR-600 is a single batch, the first one in the data. These patterns are useful for deciding where to look, but the formal test of factor-by-product association is not significant with this little data.

## 9. No operator stands out

A raw ranking would be unfair, because who ran which product was far from random. So for each batch I worked out the excess you would expect from its product alone, and compared each operator’s actual excess with that. The hollow dot is what their product mix predicts, the filled dot is what happened. The gaps are a few minutes per batch, against a typical 33 minutes of excess. The formal tests, including one that shuffles operators only within the same product, find nothing.

## 10. “No difference found” is not “no difference”

This is the honest caveat on the operator result. I simulated what would happen if one operator really were slower by a fixed amount, at the real group sizes of 8 to 11 batches, and counted how often the test would notice. A 15-minute gap, which matters operationally, would be missed four times out of five. So the right conclusion is: no large differences, and the data cannot rule out moderate ones. Nobody should be ranked on this data.

## 11. One pattern worth watching, not proof

The brief asked whether particular operators go with particular operator-error categories. The only cells that stand out are Mac with batch change and batch coding error. But the test, which shuffles whole batches between operators, says this could easily be chance, and the batch changes all happened on the start-up day, which says more about start-up than about Mac. Worth checking with more data, for example whether start-up and changeover procedures differ by shift.

## 12. Products differ only because of batch size

Raw durations can’t be compared across sizes, because the 2 L product’s minimum is longer than most 600 ml batches take in total. So products are compared on excess as a share of their own minimum time. On that basis they are all alike. Size, minimum time and the CO-2L product can’t be separated here, because CO-2L is the only 2 L product.

## 13. None of the six hypotheses was rejected

Each test was chosen for small, skewed data: rank-based tests that don’t assume normal distributions, and permutation p-values that shuffle the labels thousands of times. The two association tests shuffle whole batches, because one batch can have several downtime events and those aren’t independent. Ten robustness variants, such as using relative excess or dropping the 2 L batches, change no conclusion.

## 14. Four actions aimed at the biggest losses

These four target the causes with the most minutes. The benefit figures are simple arithmetic on the recorded minutes: for example 2,470 divided by 3,858 minus 166 saved minutes gives about 67%. They assume nothing else slows down, so treat them as targets for a trial, not forecasts.

## 15. What this data can’t say, and how to fix that

Each limitation comes with what would remove it. The most important one for people: this data cannot support any judgement about an individual operator. The most important one for the next analysis: record downtime as it happens, with times, rather than filling it in afterwards, and collect a few weeks more.

## 16. The line loses a third of its time, mostly to machines and materials, not to any one operator.

To close: 64% efficiency, three causes behind most of the loss, and no evidence that operators or products differ once you compare like with like. The numbers were checked twice: a separate script recomputes every key figure straight from the raw Excel file, and the conclusions hold under ten alternative ways of running the tests. Questions welcome.
