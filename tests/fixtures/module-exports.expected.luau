--!strict
export type Scalar = number
export const SCALE = 2
export local offset: Scalar = 1
export function scale(x: Scalar): Scalar
	return x * SCALE + offset
end
export const sample = scale(5)
assert(sample == 11)
export const double = function(x: number): number
	return x * 2
end
export function apply<T>(f: (T) -> T, x: T): T
	return f(x)
end
assert(apply(double, 3) == 6)
