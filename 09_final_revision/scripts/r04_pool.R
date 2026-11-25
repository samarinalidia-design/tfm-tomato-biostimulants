# Generic three-level pooling of the subsets in r04_sets.csv (same model as the main meta-analysis: REML, study/contrast,
# shared-control covariance, CR2 inference, prediction interval).
suppressPackageStartupMessages({library(Matrix); library(metafor); library(clubSandwich); library(data.table)})
O <- commandArgs(TRUE)[1]
X <- as.data.frame(fread(file.path(O, "r04_sets.csv"), encoding = "UTF-8", colClasses = list(character = c("study_id", "contrast_id", "sc"))))
Vm <- function(x) { n <- nrow(x); ii <- 1:n; jj <- 1:n; vv <- x$vi
  for (g in unique(x$sc[duplicated(x$sc)])) { i <- which(x$sc == g); pr <- expand.grid(a = i, b = i); pr <- pr[pr$a != pr$b, ]
    ii <- c(ii, pr$a); jj <- c(jj, pr$b); vv <- c(vv, pmin(x$covc[pr$a], x$covc[pr$b])) }
  Matrix::sparseMatrix(i = ii, j = jj, x = vv, dims = c(n, n)) }
res <- list(); keys <- paste(X$endpoint, X$set, sep = "@@")
for (key in unique(keys)) { x <- X[keys == key, ]; ns <- length(unique(x$study_id)); if (ns < 3) next
  m <- tryCatch(rma.mv(x$yi, Vm(x), random = ~ 1 | study_id / contrast_id, data = x, test = "t", sparse = TRUE, control = list(optimizer = "optim")),
                error = function(e) { cat(key, conditionMessage(e), "\n"); NULL }); if (is.null(m)) next
  rb <- tryCatch(conf_int(m, vcov = "CR2", cluster = x$study_id), error = function(e) NULL)
  lo <- if (!is.null(rb)) rb$CI_L[1] else m$ci.lb; hi <- if (!is.null(rb)) rb$CI_U[1] else m$ci.ub; se <- if (!is.null(rb)) rb$SE[1] else m$se
  W <- solve(m$V); M <- model.matrix(m); P <- W - W %*% M %*% solve(t(M) %*% W %*% M) %*% t(M) %*% W; tv <- (m$k - m$p) / sum(diag(P))
  tc <- qt(.975, max(ns - 1, 1)); pis <- sqrt(sum(m$sigma2) + se^2); mu <- as.numeric(m$b[1])
  res[[key]] <- data.frame(endpoint = x$endpoint[1], set = x$set[1], k = nrow(x), studies = ns, mu = mu, lo = lo, hi = hi, pi_lo = mu - tc * pis, pi_hi = mu + tc * pis,
    tau2_s = m$sigma2[1], tau2_w = m$sigma2[2], I2 = 100 * sum(m$sigma2) / (sum(m$sigma2) + tv), typical_v = tv, mean_v = mean(x$vi), median_v = median(x$vi))
  fwrite(do.call(rbind, res), file.path(O, "r04_pooled.csv")) }
cat("done\n")
