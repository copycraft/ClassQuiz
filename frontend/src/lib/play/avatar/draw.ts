// SPDX-FileCopyrightText: 2026 ClassQuiz contributors
//
// SPDX-License-Identifier: MPL-2.0

/**
 * Player characters, drawn as a few flat SVG shapes: no downloads, no filters, no animation, so slow
 * tablets can show them. A character is saved and sent as one short code, e.g. "2-7-4-0-1-6-3-5":
 * the chosen option of each part, in the order of PARTS. To add an option, append it to the end of
 * its list, so existing codes keep their look.
 */

export const PARTS = ['skin', 'hair', 'hair_color', 'face', 'glasses', 'costume', 'color', 'hat'] as const;
export type Part = (typeof PARTS)[number];
export type AvatarParts = Record<Part, number>;
export type Mood = 'happy' | 'sad';

const INK = '#1d1622';
const GOLD = '#f7c53b';
const STEEL = '#b8c1d1';

export const SKINS = ['#ffe0cc', '#f6c9a5', '#e8ac7e', '#cf8a5b', '#a9683f', '#8a5535', '#6e432b', '#9bd67f', '#8ec9ff'];
export const HAIR_COLORS = [
	'#1f1b24', '#4a2c1d', '#7a4a2a', '#c8571f', '#f0c35a', '#b9bcc8',
	'#d92f45', '#f279b5', '#3f7df0', '#1fb5a0', '#8a4fe0', '#f5f3ee'
];
export const COSTUME_COLORS = [
	'#6c5ce7', '#e0394f', '#f58231', '#f5bd2e', '#3aa655', '#17a2a8', '#2f7be8', '#ee6fae', '#3b3a4a', '#eef0f5'
];

const shade = (hex: string, factor: number): string =>
	'#' +
	[1, 3, 5]
		.map((i) => Math.round(parseInt(hex.slice(i, i + 2), 16) * factor))
		.map((v) => v.toString(16).padStart(2, '0'))
		.join('');
const path = (d: string, fill: string, extra = '') => `<path d="${d}" fill="${fill}" ${extra}/>`;
const line = (d: string, stroke: string, width = 3) =>
	`<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const circle = (x: number, y: number, r: number, fill: string, extra = '') =>
	`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" ${extra}/>`;
const star = (x: number, y: number, r: number, fill: string) => {
	const points = Array.from({ length: 10 }, (_, i) => {
		const angle = (Math.PI / 5) * i - Math.PI / 2;
		const radius = i % 2 ? r * 0.45 : r;
		return `${(x + radius * Math.cos(angle)).toFixed(1)},${(y + radius * Math.sin(angle)).toFixed(1)}`;
	});
	return `<polygon points="${points.join(' ')}" fill="${fill}"/>`;
};

// --- Hair: `back` goes behind the body, `front` over the face --------------------------------

interface Hair {
	back?: string;
	front: string;
}
const CROP = 'M35 53C32 30 45 21 60 21C75 21 88 30 85 53C80 44 73 41 60 41C47 41 40 44 35 53Z';
const PARTED = 'M60 21C43 21 32 32 35 60C40 51 53 43 60 31C67 43 80 51 85 60C88 32 77 21 60 21Z';

const HAIR: ((c: string, d: string) => Hair)[] = [
	() => ({ front: '' }),
	(c) => ({ front: path(CROP, c) }),
	(c) => ({ front: path('M35 55C30 30 45 18 63 20C80 21 89 35 85 55C83 47 80 42 76 38C66 45 50 45 43 40C38 44 36 49 35 55Z', c) }),
	(c) => ({ front: path('M35 53L29 37L41 36L39 20L52 27L60 12L68 27L81 20L79 36L91 37L85 53C80 44 73 41 60 41C47 41 40 44 35 53Z', c) }),
	(c, d) => ({
		front:
			[[37, 45, 9], [41, 33, 10], [52, 26, 11], [66, 25, 11], [78, 32, 10], [83, 45, 9], [52, 37, 8], [67, 37, 8]]
				.map(([x, y, r]) => circle(x, y, r, c))
				.join('') + line('M49 26a5 5 0 0 1 7-3M66 32a5 5 0 0 1 7-1M39 36a4 4 0 0 1 5-3', d, 2)
	}),
	(c) => ({ back: circle(60, 43, 37, c), front: path(CROP, c) }),
	(c) => ({
		back: path('M31 50C29 25 45 17 60 17C75 17 91 25 89 50L91 78C85 87 76 85 73 80H47C44 85 35 87 29 78Z', c),
		front: path('M35 54C32 30 45 20 60 20C75 20 88 30 85 54L83 45H37Z', c)
	}),
	(c) => ({
		back: path('M31 50C29 25 45 17 60 17C75 17 91 25 89 50L96 108H24Z', c),
		front: path(PARTED, c)
	}),
	(c, d) => ({
		back: path('M76 30C104 20 112 54 98 84C96 68 92 56 76 48Z', c) + circle(84, 36, 4, d),
		front: path(CROP, c)
	}),
	(c, d) => ({
		back: circle(35, 25, 12, c) + circle(85, 25, 12, c) + line('M30 25a5 5 0 0 1 8-3M80 25a5 5 0 0 1 8-3', d, 2),
		front: path(PARTED, c)
	}),
	(c, d) => ({
		front:
			path(PARTED, c) +
			[62, 73, 84, 95].map((y) => `<ellipse cx="33" cy="${y}" rx="7" ry="7.5" fill="${c}"/><ellipse cx="87" cy="${y}" rx="7" ry="7.5" fill="${c}"/>`).join('') +
			line('M28 67.5H38M28 78.5H38M28 89.5H38M82 67.5H92M82 78.5H92M82 89.5H92', d, 2)
	}),
	(c, d) => ({
		front: path('M50 43C45 25 48 8 60 5C72 8 75 25 70 43C65 38 55 38 50 43Z', c) + line('M60 12V34', d, 2)
	}),
	(c, d) => ({
		back: path('M34 70L26 104H94L86 70Z', d),
		front:
			path('M60 15C35 15 27 36 29 60C31 82 40 95 60 97C80 95 89 82 91 60C93 36 85 15 60 15ZM60 33C46 33 40 43 40 57C40 71 48 80 60 80C72 80 80 71 80 57C80 43 74 33 60 33Z', c, 'fill-rule="evenodd"') +
			line('M46 90Q62 98 78 86', d, 2)
	})
];
/** Hair too tall for a hat: it is flattened under one. */
const TALL_HAIR = [3, 11];

// --- Faces ----------------------------------------------------------------------------------

const eye = (x: number, y = 56) => `<ellipse cx="${x}" cy="${y}" rx="3.4" ry="4.4" fill="${INK}"/>` + circle(x + 1.2, y - 1.6, 1.2, '#fff');
const EYES = eye(50) + eye(70);
const SMILE = line('M52 67Q60 75 68 67', INK);
const LAUGH = path('M50 65H70C70 73 66 77 60 77C54 77 50 73 50 65Z', INK) + path('M54 74.5C56 71 64 71 66 74.5C64 76.500 62 77 60 77C58 77 56 76.500 54 74.5Z', '#ff7a8a');
const HAPPY_EYES = line('M45 57Q50 51 55 57M65 57Q70 51 75 57', INK);

const FACES = [
	EYES + SMILE,
	EYES + LAUGH,
	EYES + line('M53 69Q62 72 68 66', INK) + line('M65 48Q70 45 75 48', INK, 2.5),
	eye(50) + line('M65 57H75', INK) + SMILE,
	EYES + `<ellipse cx="60" cy="70" rx="4" ry="5" fill="${INK}"/>`,
	EYES + SMILE + path('M58 71H66V75A4 4 0 0 1 58 75Z', '#ff7a8a'),
	HAPPY_EYES + SMILE,
	EYES + `<rect x="50" y="65" width="20" height="8" rx="4" fill="#fff" stroke="${INK}" stroke-width="2"/>` + line('M56.500 65V73M63.500 65V73', INK, 1.5)
];
const MOODS: Record<Mood, string> = {
	happy: HAPPY_EYES + LAUGH,
	sad: EYES + line('M53 73Q60 66 67 73', INK) + line('M45 49L53 46M75 49L67 46', INK, 2.5)
};

const GLASSES = [
	'',
	`<g fill="#fff" fill-opacity=".35" stroke="${INK}" stroke-width="2.500">${circle(49, 56, 8, '#fff')}${circle(71, 56, 8, '#fff')}</g>`.replaceAll(' fill="#fff" />', '/>') + line('M57 55Q60 53 63 55', INK, 2.5),
	`<g fill="#fff" fill-opacity=".35" stroke="#e0394f" stroke-width="3"><rect x="40" y="49" width="17" height="13" rx="3"/><rect x="63" y="49" width="17" height="13" rx="3"/></g>` + line('M57 54H63', '#e0394f'),
	path('M38 50H82V55C82 62 77 65 72 65C66 65 63 61 62 56H58C57 61 54 65 48 65C43 65 38 62 38 55Z', INK) + line('M44 54L48 60M68 54L72 60', '#7d7a92', 2),
	star(49, 56, 11, GOLD) + star(71, 56, 11, GOLD) + line('M57 55H63', GOLD) + circle(49, 56, 3, INK) + circle(71, 56, 3, INK),
	line('M37 45L84 53', INK, 2.5) + path('M62 50H79C79 60 76 64 70.500 64C65 64 62 60 62 50Z', INK)
];

// --- Costumes -------------------------------------------------------------------------------

const BODY = 'M18 120C18 98 38 90 60 90C82 90 102 98 102 120Z';
const COLLAR = 'M48 90.500C50 99 70 99 72 90.500C65 89.800 55 89.800 48 90.500Z';

const COSTUMES: ((c: string, d: string, skin: string) => string)[] = [
	(c, d, s) => path(BODY, c) + path(COLLAR, s) + line('M34 120V110M86 120V110', d, 2),
	(c, d, s) => path(BODY, '#fff') + path('M27 100H93L97.500 105.500H22.500ZM19.500 111H100.500L102 117H18Z', c) + path(COLLAR, s),
	(c, d) => path(BODY, c) + path('M38 92C42 84 78 84 82 92C80 104 70 106 60 106C50 106 40 104 38 92Z', d) + line('M52 104V114M68 104V114', '#fff', 2),
	(c, d, s) => path(BODY, '#fff') + path(COLLAR, s) + path('M38 120V103H82V120Z', c) + line('M41 104L36 94M79 104L84 94', c, 6) + circle(42, 106, 2.5, GOLD) + circle(78, 106, 2.5, GOLD),
	(c, d, s) => path(BODY, c) + path(COLLAR, s) + line('M48 91C50 100 70 100 72 91', '#fff', 2.5) + `<text x="60" y="117" font-family="Arial, sans-serif" font-size="16" font-weight="900" text-anchor="middle" fill="${c === '#eef0f5' ? INK : '#fff'}">10</text>`,
	(c, d) => path(BODY, d) + path('M48 90.500L60 118L72 90.500C65 89.800 55 89.800 48 90.500Z', '#fff') + path('M57 95H63L65 112L60 118L55 112Z', '#e0394f') + path('M48 90L44 100L57 112ZM72 90L76 100L63 112Z', c),
	(c, d, s) => path('M30 90L8 120H112L90 90Z', d) + path('M26 120C26 98 40 90 60 90C80 90 94 98 94 120Z', c) + path(COLLAR, s) + path('M60 99L73 104L60 119L47 104Z', GOLD) + star(60, 107, 6, '#fff'),
	(c) => path(BODY, '#eef0f5') + `<rect x="42" y="84" width="36" height="11" rx="5.500" fill="${STEEL}"/>` + `<rect x="45" y="102" width="30" height="14" rx="3" fill="${c}"/>` + circle(52, 109, 2.5, '#e0394f') + circle(60, 109, 2.5, GOLD) + circle(68, 109, 2.5, '#7be495') + line('M28 104L34 116M92 104L86 116', STEEL),
	(c, d) => path('M12 120C14 98 38 88 60 88C82 88 106 98 108 120Z', c) + path('M50 89L60 120L70 89Z', d) + star(34, 110, 6, GOLD) + star(88, 106, 5, GOLD) + star(80, 116, 3, GOLD),
	(c, d) => path(BODY, STEEL) + path('M20 108C20 97 32 92 40 94L38 110ZM100 108C100 97 88 92 80 94L82 110Z', '#8f9bb0') + path('M48 98H72V110C72 116 66 119 60 120C54 119 48 116 48 110Z', c) + line('M60 99V118M50 106H70', d, 2.5) + line('M46 91Q60 97 74 91', '#8f9bb0'),
	(c, d, s) => path(BODY, '#fff') + path('M27 100H93L97.500 105.500H22.500ZM19.500 111H100.500L102 117H18Z', INK) + path('M18 120C18 98 34 92 46 91L42 120ZM102 120C102 98 86 92 74 91L78 120Z', c) + path(COLLAR, s) + line('M40 104V104M41 112V112M80 104V104M79 112V112', GOLD, 4),
	(c, d) => path(BODY, '#fff') + path('M48 90.500L60 112L72 90.500C65 89.800 55 89.800 48 90.500Z', c) + line('M48 91L60 112V120M72 91L60 112', '#c9d0dd', 2) + line('M44 93C40 104 50 104 48 112M76 93C80 102 76 106 76 108', '#4b5568', 2.5) + circle(76, 111, 3.5, STEEL),
	(c, d) => path(BODY, c) + path('M44 120C44 104 50 97 60 97C70 97 76 104 76 120Z', '#fff6d8') + line('M49 106H71M47 113H73', d, 2) + path('M22 104L12 100L20 112ZM98 104L108 100L100 112Z', GOLD)
];

// --- Hats -----------------------------------------------------------------------------------

interface Hat {
	draw: (c: string, d: string) => string;
	covers?: boolean; // sits over the hair, so tall hair is flattened
}
const HATS: Hat[] = [
	{ draw: () => '' },
	{ covers: true, draw: (c, d) => path('M33 40C33 20 46 13 60 13C74 13 87 20 87 40Z', c) + path('M58 36H96C102 36 103 43 97 43H58Z', d) + circle(60, 13, 3, d) },
	{ covers: true, draw: (c, d) => path('M33 38C33 18 46 11 60 11C74 11 87 18 87 38Z', c) + `<rect x="30" y="33" width="60" height="11" rx="5.500" fill="${d}"/>` + circle(60, 9, 7, '#fff') },
	{ covers: true, draw: (c, d) => path('M36 38C46 32 52 14 66 0C66 14 76 30 84 38Z', c) + `<ellipse cx="60" cy="39" rx="38" ry="7" fill="${d}"/>` + star(58, 26, 6, GOLD) + star(68, 14, 3, GOLD) },
	{ draw: () => path('M36 38V14L48 26L60 9L72 26L84 14V38Z', GOLD) + path('M36 32H84V39H36Z', '#e0a21b') + circle(60, 29, 3.5, '#e0394f') + circle(46, 31, 2.5, '#2f7be8') + circle(74, 31, 2.5, '#2f7be8') },
	{ covers: true, draw: () => path('M22 40C32 34 34 12 60 12C86 12 88 34 98 40C84 45 36 45 22 40Z', INK) + line('M24 40C40 44 80 44 96 40', GOLD, 2.5) + circle(60, 25, 6, '#fff') + path('M56 29H64V34H56Z', '#fff') + circle(57.5, 25, 1.7, INK) + circle(62.5, 25, 1.7, INK) },
	{ draw: () => circle(60, 53, 41, '#cfe8ff', `fill-opacity=".14" stroke="${STEEL}" stroke-width="4"`) + line('M32 40C35 31 41 25 49 22', '#fff', 4) },
	{ covers: true, draw: (c, d) => path('M32 62V42C32 20 46 12 60 12C74 12 88 20 88 42V62H81V45H39V62Z', STEEL) + path('M39 42H81V48H39Z', '#8f9bb0') + path('M58 13C56 0 70-2 84 6C76 7 70 10 63 14Z', c) },
	{ draw: (c, d) => line('M33 54C30 8 90 8 87 54', d, 6) + `<rect x="25" y="46" width="13" height="21" rx="6" fill="${c}"/><rect x="82" y="46" width="13" height="21" rx="6" fill="${c}"/>` },
	{ draw: () => line('M36 38C46 28 74 28 84 38', '#3aa655', 5) + ([[38, 36, '#ee6fae'], [49, 30, GOLD], [60, 28, '#e0394f'], [71, 30, '#fff'], [82, 36, '#8a4fe0']] as [number, number, string][]).map(([x, y, c]) => [0, 1, 2, 3, 4].map((i) => circle(+(x + 4 * Math.cos(i * 1.257)).toFixed(1), +(y + 4 * Math.sin(i * 1.257)).toFixed(1), 3, c)).join('') + circle(x, y, 2.2, c === GOLD ? '#a9683f' : GOLD)).join('') },
	{ draw: (c, d) => path('M34 36L32 8L54 23ZM86 36L88 8L66 23Z', c) + path('M38 29L37 16L47 23ZM82 29L83 16L73 23Z', '#ffb3c7') + line('M35 38C42 22 78 22 85 38', d, 4) },
	{ draw: (c) => path('M60-2L78 34C70 38 50 38 42 34Z', c) + line('M52 17L66 11M47 27L73 20M56 35L77 30', '#fff', 3) + circle(60, 0, 5, GOLD) },
	{ covers: true, draw: () => path('M38 40V26H82V40C74 34 46 34 38 40Z', INK) + path('M60 8L102 23L60 38L18 23Z', '#3b3a4a') + line('M60 23L94 27V42', GOLD, 2.5) + circle(94, 43, 3.5, GOLD) }
];

// --- Putting it together --------------------------------------------------------------------

export const COUNTS: AvatarParts = {
	skin: SKINS.length,
	hair: HAIR.length,
	hair_color: HAIR_COLORS.length,
	face: FACES.length,
	glasses: GLASSES.length,
	costume: COSTUMES.length,
	color: COSTUME_COLORS.length,
	hat: HATS.length
};

export const encode = (parts: AvatarParts): string => PARTS.map((p) => parts[p]).join('-');

/** Codes come from other players' devices: anything unknown falls back to the first option. */
export const decode = (code: string): AvatarParts => {
	const numbers = code.split('-').map(Number);
	return Object.fromEntries(
		PARTS.map((p, i) => [p, Number.isInteger(numbers[i]) && numbers[i] >= 0 && numbers[i] < COUNTS[p] ? numbers[i] : 0])
	) as AvatarParts;
};

const pick = (next: (count: number) => number): AvatarParts =>
	({
		skin: next(7), // the green and blue skins are for those who choose them
		hair: 1 + next(11), // likewise bald and the headscarf
		hair_color: next(COUNTS.hair_color),
		face: next(COUNTS.face),
		glasses: next(3) ? 0 : next(COUNTS.glasses),
		costume: next(COUNTS.costume),
		color: next(COUNTS.color),
		hat: next(2) ? 0 : next(COUNTS.hat)
	}) as AvatarParts;

export const random_avatar = (): string => encode(pick((count) => Math.floor(Math.random() * count)));

/** For players without a character (e.g. hardware controllers): always the same one for a name. */
export const avatar_from_name = (name: string): string => {
	let hash = 2166136261;
	for (const char of name) hash = Math.imul(hash ^ char.codePointAt(0), 16777619);
	return encode(
		pick((count) => {
			hash = Math.imul(hash ^ (hash >>> 15), 2246822507);
			return (hash >>> 8) % count;
		})
	);
};

/** The shapes inside the character's <svg viewBox="0 -8 120 128">. Built from the constants above only. */
export const draw = (code: string, mood?: Mood): string => {
	const a = decode(code);
	const skin = SKINS[a.skin];
	const skin_dark = shade(skin, 0.84);
	const hat = HATS[a.hat];
	const color = COSTUME_COLORS[a.color];
	const color_dark = shade(color, 0.72);
	const hair_color = HAIR_COLORS[a.hair_color];
	const style = hat.covers && TALL_HAIR.includes(a.hair) ? 1 : a.hair;
	const hair = HAIR[style](hair_color, shade(hair_color, 0.7));
	return (
		(hair.back ?? '') +
		path('M51 72H69V93C66 99 54 99 51 93Z', skin_dark) +
		COSTUMES[a.costume](color, color_dark, skin_dark) +
		circle(36, 57, 5.5, skin_dark) +
		circle(84, 57, 5.5, skin_dark) +
		`<rect x="36" y="27" width="48" height="55" rx="24" fill="${skin}"/>` +
		`<g fill="#ff6b81" fill-opacity=".28"><circle cx="43" cy="66" r="4.500"/><circle cx="77" cy="66" r="4.500"/></g>` +
		(mood ? MOODS[mood] : FACES[a.face]) +
		GLASSES[a.glasses] +
		hair.front +
		hat.draw(color, color_dark)
	);
};
