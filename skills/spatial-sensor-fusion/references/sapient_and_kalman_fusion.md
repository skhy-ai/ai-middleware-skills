# SAPIENT & Kalman Fusion Reference

- **Time Alignment**: Predict older tracks forward to the fusion epoch $\Delta t$ before computing Mahalanobis gating distance.
- **Covariance Consistency**: Never fuse correlated tracks without covariance intersection or information-matrix decorrelation.
- **Confidence Calibration**: Calibrate EO/IR detector scores separately from radar SNR before weighted track scoring.
