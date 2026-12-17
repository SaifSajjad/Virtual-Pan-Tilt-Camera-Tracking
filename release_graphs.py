"""Create submission graphs from saved measurements only; no new training."""
import csv
import numpy as np
from common import ROOT, pyplot, write_csv

OUT = ROOT/'results'/'submission_qa'/'graphs'


def rows(path):
    with path.open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt = pyplot()
    measured = rows(ROOT/'results'/'final_optimization'/'comparison_summary.csv')
    metrics = ('mean_error_px', 'success_rate', 'loss_rate', 'camera_movements', 'cumulative_reward')
    titles = ('Tracking error (px)', 'Tracking success (%)', 'Target loss (%)',
              'Camera movements / episode', 'Original cumulative reward / episode')
    for metric, title in zip(metrics, titles):
        selected = [r for r in measured if r['pattern'] == 'all']
        scale = 100 if 'rate' in metric else 1
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.bar([r['controller'] for r in selected], [float(r[metric])*scale for r in selected],
               yerr=[float(r[metric+'_std'])*scale for r in selected], capsize=4,
               color=['#4d8ff5', '#9daabd', '#28b99e', '#eab464'])
        ax.set_ylabel(title)
        ax.set_title('Fresh paired test | 48 paths | all three RL training seeds')
        if 'rate' in metric:
            ax.set_ylim(bottom=0)
        fig.text(.5, .015, 'Whiskers: episode standard deviation; shared paths, not confidence intervals.', ha='center', fontsize=9)
        fig.tight_layout(rect=(0, .04, 1, 1))
        fig.savefig(OUT/f'{metric}.png', dpi=170)
        plt.close(fig)
    # Version-2 training curves. Reward horizons agree within this figure.
    logs = [rows(ROOT/'results'/'improved'/f'train_seed{s}.csv') for s in (42, 123, 456)]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, metric, label in zip(axes, ('mean_error_px', 'cumulative_reward'),
                                 ('Training mean error (px)', 'Unchanged training episode reward')):
        values = np.array([[float(r[metric]) for r in log] for log in logs])
        smooth = np.array([np.convolve(v, np.ones(40)/40, mode='valid') for v in values])
        x = np.arange(40, values.shape[1]+1)
        mean, sd = smooth.mean(axis=0), smooth.std(axis=0, ddof=1)
        for seed, v in zip((42, 123, 456), smooth):
            ax.plot(x, v, alpha=.5, linewidth=.8, label=f'seed {seed}')
        ax.plot(x, mean, color='#182a42', linewidth=1.5, label='3-seed mean')
        ax.fill_between(x, mean-sd, mean+sd, color='#2878b5', alpha=.14)
        ax.set(xlabel='Episode (360 steps)', ylabel=label)
    axes[0].legend(fontsize=8)
    fig.suptitle('Verified improved training | 40-episode mean | band: SD across 3 training seeds')
    fig.tight_layout()
    fig.savefig(OUT/'learning_curves.png', dpi=170)
    plt.close(fig)
    # Historical learning-rate experiment: no new test-based optimization.
    alpha_rows = rows(ROOT/'results'/'alpha_evaluation_episodes.csv')
    summaries = []
    for alpha in (.01, .1, .5):
        record = dict(alpha=alpha)
        for metric in metrics:
            seed_means = [np.mean([float(r[metric]) for r in alpha_rows if
                          float(r['alpha']) == alpha and int(r['training_seed']) == seed])
                          for seed in (42, 123, 456)]
            record[metric] = float(np.mean(seed_means))
            record[metric+'_seed_std'] = float(np.std(seed_means, ddof=1))
        summaries.append(record)
    write_csv(OUT/'historical_alpha_summary.csv', summaries)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    for ax, metric, label in zip(axes, ('mean_error_px', 'cumulative_reward'), ('Error (px)', 'Original reward')):
        ax.bar([str(r['alpha']) for r in summaries], [r[metric] for r in summaries],
               yerr=[r[metric+'_seed_std'] for r in summaries], capsize=4,
               color=['#4d8ff5', '#28b99e', '#eab464'])
        ax.set(xlabel='Learning rate', ylabel=label)
    fig.suptitle('Historical original-agent alpha experiment | 300 x 240 steps/seed\nWhiskers: SD of 3 training-seed means; original saved test results')
    fig.tight_layout()
    fig.savefig(OUT/'learning_rate_experiment.png', dpi=170)
    plt.close(fig)
    print('Generated submission graphs from actual saved logs and evaluation rows.')


if __name__ == '__main__':
    main()
