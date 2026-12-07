"""Vortex: evolve the shape with the full 6-DOF simulation as the reward.

CMA-ES (an evolution strategy): each generation mutates the shape genes at random, spins every
child on the simulated table under several finger launches, and learns from the ranking which
directions of change pay off (it adapts its mutation distribution). Restarts alternate between
refining the champion and exploring from a random shape with a larger population.

Run:  python evolve.py <until HH:MM>   (live page: http://127.0.0.1:8765/evolution.html)
      python evolve.py --finalize      (3MF + props from the champion saved so far)
"""
import ctypes, datetime, json, os, subprocess, sys, time
import multiprocessing as mp
import numpy as np, cma
from design import evaluate, finalize, genome, unit, GENES, VERSION, NAME, as_printed
from simulate import spin_test, run

LAUNCHES = [(3, 0.02, 1.0), (4, 0.03, 1.0), (8, 0.08, 1.0), (5, 0.05, 0.8)]   # tilt deg, push m/s, twist energy
NORMAL_WEIGHT = 0.90   # prioritise the normal 4-degree finger launch; keep 10% weight on all-launch robustness
TARGET_SPIN = 180.0    # seconds: 3-minute design target
STATE, BASE = f'evo_{VERSION}.json', 'V1:vortex_V1_props.json'   # from git history (tag V1)


def exam(d):
    printed = as_printed(d)
    return [spin_test(printed, *L)[0] for L in LAUNCHES]


def fitness(x):
    """Reward prioritises the normal 4-degree launch, with a 25% all-launch mean for robustness."""
    try:
        d = evaluate(genome(x))
        if d is None:
            return 0.0, None
        times = exam(d)
        score = NORMAL_WEIGHT * times[1] + (1 - NORMAL_WEIGHT) * float(np.mean(times))
        xy = np.round(np.array(d['p'].simplify(0.05).exterior.coords), 2).tolist()
        return float(score), dict(times=[round(t, 1) for t in times], score=round(score, 1), m=round(d['m'] * 1e3, 2),
                                           touch=round(d['touch'], 2), outline=xy)
    except Exception:
        return 0.0, None


def save(state):
    tmp = STATE + '.tmp'
    json.dump(state, open(tmp, 'w'))
    for _ in range(20):                       # the server may be reading the file
        try:
            return os.replace(tmp, STATE)
        except PermissionError:
            time.sleep(0.1)


def final(state):
    g = state['best']['genome']
    d = finalize(g, NAME, f'vortex_{VERSION}', f'Vortex_{VERSION}.3mf')
    printed = as_printed(d)
    printed.update(name=f'{NAME} — as-printed P1S estimate', mesh=f'vortex_{VERSION}_mesh.bin')
    json.dump(printed, open(f'vortex_{VERSION}_printed_estimate_props.json', 'w'), indent=1)
    state['final'] = dict(times=exam(d), std=run(printed, f'run_{VERSION}')['t'],
                          hard=run(printed, f'run_{VERSION}_hard', tilt0=8, v0=0.08)['t'],
                          m_ideal=d['m'], m_print_est=printed['m'], l=printed['l'],
                          touch=d['touch'], wc=printed['wc'], w0=printed['w0'])
    save(state)
    print('final', json.dumps(state['final']))


def main(until):
    if os.name == 'nt':
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)    # keep Windows awake while running
    now = datetime.datetime.now()
    end = now.replace(hour=int(until[:2]), minute=int(until[3:]), second=0)
    end += datetime.timedelta(days=end <= now)
    seed = json.load(open(f'seed_{VERSION}.json'))
    base = json.loads(subprocess.check_output(['git', 'show', BASE]))
    if os.path.exists(STATE):
        state = json.load(open(STATE))
    else:
        seed_x = unit(seed)
        seed_reward, seed_details = fitness(seed_x)
        state = dict(version=VERSION, evals=0, gen=0, restart=-1, hist=[],
                     best=dict(reward=seed_reward, x=seed_x, genome=seed, found=0, restart=-1, **seed_details),
                     baseline=dict(times=[round(t, 1) for t in exam(base)]), seed_outline=seed_details['outline'])
    state['baseline']['mean'] = float(np.mean(state['baseline']['times']))
    state['end'] = end.isoformat(timespec='minutes')
    rng = np.random.default_rng(len(state['hist']))
    pool = mp.Pool(max(1, os.cpu_count() - 1))
    t_start = time.time() - (state['hist'][-1][1] if state['hist'] else 0)
    while datetime.datetime.now() < end:
        k = state['restart'] = state['restart'] + 1
        best = state['best']
        if k == 0 or best is None: x0, s0 = unit(seed), 0.15                 # start from the current version's seed
        elif k % 2: x0, s0 = best['x'], 0.05                                  # refine the champion
        else: x0, s0 = rng.random(len(GENES)).tolist(), 0.3                   # explore elsewhere
        pop = min(28 * 2 ** (k // 2), 448)
        es = cma.CMAEvolutionStrategy(x0, s0, dict(bounds=[0, 1], popsize=pop, seed=k + 1, verbose=-9))
        print(f'restart {k}: pop {pop}, sigma {s0}', flush=True)
        while not es.stop() and datetime.datetime.now() < end:
            X = es.ask()
            try:
                res = pool.map_async(fitness, X).get(timeout=900)
            except mp.TimeoutError:                                           # never hang: drop the batch, new workers
                pool.terminate(); pool = mp.Pool(max(1, os.cpu_count() - 1)); res = [(0.0, None)] * len(X)
                print('batch timed out', flush=True)
            R = np.array([r for r, _ in res])
            es.tell(X, (-R).tolist())
            state['evals'] += len(X); state['gen'] += 1
            i = int(R.argmax())
            if state['best'] is None or R[i] > state['best']['reward']:
                state['best'] = dict(reward=float(R[i]), x=[float(v) for v in X[i]], genome=genome(X[i]),
                                     found=state['evals'], restart=k, **res[i][1])
                print(f"champion score {R[i]:.1f} s; normal launch {res[i][1]['times'][1]:.1f} s / {TARGET_SPIN:.0f} s target (gen {state['gen']}, evals {state['evals']})", flush=True)
            state['hist'].append([state['evals'], round(time.time() - t_start), round(float(R.max()), 2),
                                  round(float(np.median(R)), 2), round(state['best']['reward'], 2), k])
            if len(state['hist']) > 4000: state['hist'] = state['hist'][::2]
            order = np.argsort(-R)[:24]
            state.update(pop=pop, sigma=float(es.sigma), now=datetime.datetime.now().isoformat(timespec='seconds'),
                         population=[res[j][1]['outline'] for j in order if res[j][1]])
            save(state)
    pool.terminate()
    final(state)


if __name__ == '__main__':
    if sys.argv[1] == '--finalize':
        final(json.load(open(STATE)))
    else:
        main(sys.argv[1])
