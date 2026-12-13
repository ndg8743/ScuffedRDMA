import ThesisMath
/-! Prints the axioms every main theorem of this project depends on. Run: `lake env lean Axioms.lean`.
A theorem that used `sorry` would list `sorryAx`. -/
-- Proposition 5.4
#print axioms Thesis.Throughput.writes_bound
#print axioms Thesis.Throughput.throughput_bound
#print axioms Thesis.Throughput.throughput_bound_long_period
#print axioms Thesis.Throughput.throughput_bound_long_period_of_run
-- Proposition 6.2
#print axioms Thesis.Objective.J_strictConvexOn
#print axioms Thesis.Objective.J_unique_minimizer
-- Proposition 6.3
#print axioms Thesis.Cutoff.cutoff_representable
-- Lemma 6.7
#print axioms Thesis.Rotation.sylvester_mul_transpose
#print axioms Thesis.Rotation.R_mul_transpose
#print axioms Thesis.Rotation.R_transpose_mul
#print axioms Thesis.Rotation.R_inner
#print axioms Thesis.Rotation.R_norm_sq
-- Lemma 6.8
#print axioms Thesis.Rotation.rotated_coordinate_moments
-- Proposition 6.9
#print axioms Thesis.LloydMax.thresholds_at_midpoints
#print axioms Thesis.LloydMax.levels_at_means
#print axioms Thesis.LloydMax.conditions_for_minimum
-- Lemma 6.10
#print axioms Thesis.Sketch.sign_mean
-- Proposition 6.11
#print axioms Thesis.Sketch.unbiased
-- Proposition 6.12
#print axioms Thesis.Sketch.std_le
-- Propositions 6.11 and 6.12: the estimate is square-integrable
#print axioms Thesis.Sketch.memLp_estimate
-- Proposition 6.15, detection for polynomials over the field with two elements
#print axioms Thesis.CrcDetection.crc32_one_bit_detected
#print axioms Thesis.CrcDetection.crc32_burst_detected
#print axioms Thesis.CrcDetection.order_of_x
#print axioms Thesis.CrcDetection.crc32_two_bits_detected
-- Proposition 6.15, the bit-level arithmetic, the order of x and the checksum function of the tier
#print axioms Thesis.CrcComputation.toPoly_G
#print axioms Thesis.CrcComputation.mulmod_spec
#print axioms Thesis.CrcComputation.powx_spec
#print axioms Thesis.CrcComputation.order_of_x_crc32
#print axioms Thesis.CrcComputation.crc32_two_bits_detected'
#print axioms Thesis.CrcComputation.remainder_eq_iff
#print axioms Thesis.CrcComputation.crc32_eq_iff
#print axioms Thesis.CrcComputation.crc32_detects_one_bit
#print axioms Thesis.CrcComputation.crc32_detects_two_bits
#print axioms Thesis.CrcComputation.crc32_detects_burst
#print axioms Thesis.CrcComputation.crc32_detects_four_bytes
#print axioms Thesis.CrcComputation.random_change_unreported
#print axioms Thesis.CrcComputation.random_change_unreported_probability
#print axioms Thesis.CrcComputation.random_change_unreported_given_change
#print axioms Thesis.CrcComputation.random_change_unreported_probability_given_change
#print axioms Thesis.CrcComputation.crc32_unreported_iff
