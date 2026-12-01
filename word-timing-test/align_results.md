# Bangla alignment test

functions: alignment_utils, ctc_forced_aligner, forced_align, generate_emissions, get_alignments, get_spans, get_uroman_tokens, load_alignment_model, load_audio, merge_repeats, merge_segments, norm_config, postprocess_results, preprocess_text, split_text, text_normalize, text_utils
- load_alignment_model(device: str, model_path: str = 'MahmoudAshraf/mms-300m-1130-forced-aligner', attn_implementation: str = None, dtype: torch.dtype = torch.float32)
- generate_emissions(model, audio_waveform: torch.Tensor, window_length=30, context_length=2, batch_size=4)
- preprocess_text(text, romanize, language, split_size='word', star_frequency='segment')
- get_alignments(emissions: torch.Tensor, tokens: list, tokenizer)
- get_spans(tokens, segments, blank)
- postprocess_results(text_starred: list, spans: list, stride: float, scores: numpy.ndarray, merge_threshold: float = 0.0)
model load 13.6s
## Nafse OmniVoice (5.7s audio, 1.2s)

আসসালামু[0.18-0.68] আলাইকুম।[0.76-1.20] আজ[1.74-1.88] আমরা[1.94-2.18] এমন[2.28-2.48] একটি[2.52-2.72] কথা[2.76-3.04] শুনব,[3.06-3.34] যা[3.80-3.92] আমাদের[3.98-4.28] হৃদয়কে[4.34-4.72] শান্ত[4.76-5.10] করবে।[5.14-5.66]

## Edge bn (6.1s audio, 1.2s)

বিপদে[0.26-0.60] ধৈর্য[0.66-0.96] ধরুন,[1.02-1.30] কারণ[1.50-1.74] আল্লাহ[1.82-2.10] ধৈর্যশীলদের[2.14-2.74] সাথে[2.82-3.00] আছেন[3.06-3.36] এবং[3.48-3.68] তিনি[3.72-3.90] কখনো[3.96-4.30] তাদের[4.34-4.58] ছেড়ে[4.62-4.86] যান[4.88-5.06] না।[5.12-6.10]
