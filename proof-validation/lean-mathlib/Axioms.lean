import ThesisMath
/-! Prints the axioms every main theorem of this project depends on. Run: `lake env lean Axioms.lean`.
A theorem that used `sorry` would list `sorryAx`. -/
-- Proposition 5.4
#print axioms Thesis.Throughput.writes_bound
#print axioms Thesis.Throughput.throughput_bound
#print axioms Thesis.Throughput.throughput_bound_long_period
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
-- Proposition 6.15, detection for polynomials over the field with two elements
#print axioms Thesis.CrcDetection.crc32_one_bit_detected
#print axioms Thesis.CrcDetection.crc32_burst_detected
#print axioms Thesis.CrcDetection.order_of_x
#print axioms Thesis.CrcDetection.crc32_two_bits_detected
