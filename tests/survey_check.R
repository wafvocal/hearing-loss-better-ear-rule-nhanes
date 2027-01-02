# Fits the same model with the R survey package, for comparison with
# ear_rule.ordinal.
suppressPackageStartupMessages(library(survey))
folder <- commandArgs(trailingOnly = TRUE)[1]
d <- read.csv(file.path(folder, "data.csv"))
d$y <- factor(d$y, ordered = TRUE)
d$g <- d$g == "True"
full <- svydesign(ids = ~u, strata = ~s, weights = ~w, data = d, nest = TRUE)
fit <- svyolr(y ~ a + b, design = subset(full, g))
terms <- c("a", "b")
result <- data.frame(
  estimate = coef(fit)[terms],
  se = sqrt(diag(vcov(fit)))[terms]
)
write.csv(result, file.path(folder, "result.csv"), row.names = FALSE)
