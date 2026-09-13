import { describe, it, expect } from 'vitest';
import { hello } from '../src';

describe('hello', () => {
  it('should greet', () => {
    expect(hello('World')).toBe('Hello, World!');
  });
});
