// Types for deploy/package-sets.mjs.
import type { PackageSets, UrlSet } from './release.mjs';
export function packageFiles(packages: PackageSets | undefined, names: string[]): UrlSet;
