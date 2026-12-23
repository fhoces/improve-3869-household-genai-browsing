# Second calculation of every estimate with the R package fixest.   Rscript second.R <households.csv> <out.csv>
suppressMessages(library(fixest)); setFixest_notes(FALSE)
a <- commandArgs(TRUE); h <- read.csv(a[1])
logs <- c("d_ln_all","d_ln_leisure","d_ln_productive","d_ln_mixed"); shares <- c("d_share_leisure","d_share_productive","d_share_mixed")
many <- function(d) d[ave(d$weight, d$cell, FUN = length) > 1, ]
iv <- many(h[h$in_iv == 1, ]); ols <- many(h); out <- NULL
row <- function(t, c, m, x) { k <- coeftable(m); data.frame(table = t, column = c, estimate = k[x, 1], se = k[x, 2], n = m$nobs) }
f <- function(s) as.formula(s)
y5 <- c("used_chatgpt", "gpt_share_2024", logs)
for (i in seq_along(y5)) out <- rbind(out, row("V", i, feols(f(paste(y5[i], "~ ln_exposure + category_exposure + labelled_share | cell")), iv, weights = ~weight, cluster = ~cell), "ln_exposure"))
for (i in seq_along(c(logs, shares))) {
  y <- c(logs, shares)[i]
  out <- rbind(out, row("VI", i, feols(f(paste(y, "~ category_exposure + labelled_share | cell | used_chatgpt ~ ln_exposure")), iv, weights = ~weight, cluster = ~cell), "fit_used_chatgpt"))
  out <- rbind(out, row("IA.2", i, feols(f(paste(y, "~ used_chatgpt | cell")), ols, weights = ~weight, cluster = ~cell), "used_chatgpt")) }
write.csv(out, a[2], row.names = FALSE)
