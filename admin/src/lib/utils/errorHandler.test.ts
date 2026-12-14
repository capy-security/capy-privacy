import { describe, expect, it } from 'vitest';
import { getErrorDetails, getErrorMessage } from './errorHandler';

describe('getErrorMessage', () => {
	it('returns default for non-objects', () => {
		expect(getErrorMessage(null)).toBe('An error occurred');
		expect(getErrorMessage('x', 'fallback')).toBe('fallback');
	});

	it('reads FastAPI string detail', () => {
		expect(getErrorMessage({ detail: 'Nope' })).toBe('Nope');
	});

	it('joins FastAPI validation detail arrays', () => {
		expect(
			getErrorMessage({
				detail: [{ msg: 'required' }, { msg: 'invalid' }]
			})
		).toBe('required, invalid');
	});

	it('reads ApiResponse failure envelope', () => {
		expect(
			getErrorMessage({
				success: false,
				message: 'Denied',
				data: { detail: 'role' }
			})
		).toBe('Denied: role');
	});

	it('reads plain message field', () => {
		expect(getErrorMessage({ message: 'boom' })).toBe('boom');
	});
});

describe('getErrorDetails', () => {
	it('splits envelope message and detail', () => {
		expect(
			getErrorDetails({
				success: false,
				message: 'Denied',
				data: { detail: 'role' }
			})
		).toEqual({ message: 'Denied', detail: 'role' });
	});

	it('returns null detail for plain message', () => {
		expect(getErrorDetails({ message: 'boom' })).toEqual({
			message: 'boom',
			detail: null
		});
	});
});
