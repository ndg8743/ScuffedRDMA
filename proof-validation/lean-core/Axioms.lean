import ThesisCore
/-! Prints the axioms every main theorem of this project depends on. Run: `lake env lean Axioms.lean`.
A theorem that used `sorry` would list `sorryAx`. -/
-- Proposition 2.1
#print axioms Thesis.CacheExact.cache_exact
#print axioms Thesis.CacheExact.output_exact
-- Proposition 5.1
#print axioms Thesis.Channel.one_token
#print axioms Thesis.Channel.slot_free_when_credit_held
#print axioms Thesis.Channel.not_overwritten_while_read
-- Lemma 5.5
#print axioms Thesis.Channel.staging_not_reused_early
-- Proposition 5.2
#print axioms Thesis.Notify.notification_follows_data
#print axioms Thesis.Notify.known_only_from_completion
#print axioms Thesis.Notify.separate_message_can_precede_data
-- Proposition 5.3
#print axioms Thesis.Reassembly.reassembly_any_order
#print axioms Thesis.Reassembly.reassembly_with_repeats
#print axioms Thesis.Reassembly.blob_delivered_once
#print axioms Thesis.Reassembly.blob_not_delivered_early
#print axioms Thesis.Reassembly.only_sent_blobs_delivered
#print axioms Thesis.Reassembly.reassembly_and_delivery_any_order
-- Proposition 5.4, the protocol's side: a slot is written at most once more than its credit completes a round trip
#print axioms Thesis.Channel.writes_eq_trips
#print axioms Thesis.Channel.writes_in_period_le
-- Proposition 6.1
#print axioms Thesis.PhaseDetector.never_decode
-- Proposition 6.4
#print axioms Thesis.RuleTree.each_field_belongs_to_one_rule
-- Proposition 6.5
#print axioms Thesis.RuleTree.run_eq_runFull
-- Proposition 6.6
#print axioms Thesis.RuleTree.cost_le_policySize
-- Proposition 6.13
#print axioms Thesis.Allocator.offsets_are_multiples
#print axioms Thesis.Allocator.batch_offset_is_multiple
#print axioms Thesis.Allocator.write_is_aligned
#print axioms Thesis.Allocator.read_is_aligned
#print axioms Thesis.Allocator.buffer_address_is_multiple
-- Proposition 6.14
#print axioms Thesis.Allocator.no_two_blocks_share_space
#print axioms Thesis.Allocator.allocateBatch_inv
-- Proposition 6.15, the computed facts about the generator
#print axioms Thesis.Crc32.degree_32
#print axioms Thesis.Crc32.constant_term_1
#print axioms Thesis.Crc32.fifteen_terms
#print axioms Thesis.Crc32.factors
#print axioms Thesis.Crc32.pow_order
#print axioms Thesis.Crc32.pow_proper_divisors
#print axioms Thesis.Crc32.crc32_check
#print axioms Thesis.Crc32.odd_change_unreported
