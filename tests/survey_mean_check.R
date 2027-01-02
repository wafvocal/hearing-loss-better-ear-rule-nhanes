# Averages one column with the R survey package, for comparison with
# ear_rule.prediction. Usage: Rscript survey_mean_check.R <folder>
suppressPackageStartupMessages(library(survey))
folder <- commandArgs(trailingOnly = TRUE)[1]
data <- read.csv(file.path(folder, "data.csv"))
data$g <- as.logical(data$g)
full <- svydesign(ids = ~u, strata = ~s, weights = ~w, data = data, nest = TRUE)
found <- svymean(~v, subset(full, g))
write.csv(
  data.frame(mean = coef(found), se = as.numeric(SE(found))),
  file.path(folder, "result.csv"), row.names = FALSE
)
