# Part 16 known limitations and remediation list

## Known limitations

- No approved labelled street-dog health-image dataset is present, so Part 9 has no trained
  performance claim and the default health predictor abstains.
- Identity quality depends on reference-photo coverage, pose, lighting, occlusion, and the
  local model hardware. A unit-test score is not a field accuracy estimate.
- Vet lookup depends on external map services and can be unavailable or incomplete.
- The local prototype's governance role matrix is implemented in the service layer; a
  production deployment must connect it to a trusted contributor identity provider.
- The live cross-process HTTP probe is blocked by this Windows execution environment, so
  runtime photo-match/chat latency is not claimed here.

## Remediation list

1. Collect an approved, consented, subject-grouped health dataset and train/calibrate a
   measured checkpoint.
2. Run the multi-photographer pilot from `part16_evaluation_protocol.md`.
3. Obtain veterinary/rescue wording review and complete every unchecked sign-off item.
4. Repeat performance and deployment rehearsal on the target competition hardware/network.
5. Replace process-local rate limiting with shared storage before multi-instance deployment.
