import { EXAMPLE_PROMPTS, type ExamplePrompt } from '../data/examplePrompts';
import { matchPinyin } from './pinyinMatch';

export function getFilteredPrompts(filter: string): ExamplePrompt[] {
  if (!filter) return EXAMPLE_PROMPTS;
  return EXAMPLE_PROMPTS.filter(
    p =>
      matchPinyin(p.title, filter) ||
      matchPinyin(p.query, filter) ||
      (p.aliases?.some(a => matchPinyin(a, filter)) ?? false)
  );
}
