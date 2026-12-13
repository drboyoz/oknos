const paths={
 read:'M12 6Q7 2 2 5v15q5-3 10 0 5-3 10 0V5q-5-3-10 1v14',
 audio:'M2 10v4m4-8v12m4-15v18m4-14v10m4-12v14m4-9v4',
 pod:'M3 16v-4a9 9 0 0 1 18 0v4M3 14h4v7H5a2 2 0 0 1-2-2zm18 0h-4v7h2a2 2 0 0 0 2-2z',
 gate:'M4 20l5-1L21 7l-4-4L5 15zM14 6l4 4M13 21h8',words:'M3 19l6-15 6 15M5 14h8m7 5v-8a4 4 0 1 0 0 7',
 forms:'M3 7h17l-4-4m5 14H4l4 4M3 12h12',
 check:'M5 12l5 5L20 6', next:'M9 5l7 7-7 7', arrow:'M3 12h17m-7-7 7 7-7 7', back:'M21 12H4m7-7-7 7 7 7',
 moon:'M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12z',sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',
 map:'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15m6-12v15',
 dash:'M3 4h7v7H3zM14 4h7v7h-7zM3 15h7v5H3zM14 15h7v5h-7z',
 exam:'M6 3h12v18l-6-4-6 4zM9 10l2 2 4-5',review:'M4 12a8 8 0 1 1 2 5M4 5v7h7',
 play:'M6 4v16l13-8z', close:'M5 5l14 14m0-14L5 19',list:'M4 6h16M4 12h16M4 18h16'
}
function icon(n){return `<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[n]}"/></svg>`}
