"""Send named project images to the dedicated Claude visual review chat."""
import argparse
from pathlib import Path
import time

from orders import ORDER_ID, claude_run, digest, quota_policy, quota_rejected, w


def review(ticket, prompt, images):
    if not ORDER_ID.fullmatch(ticket):
        raise ValueError('Invalid review ticket')
    images = [p.resolve(strict=True) for p in images]
    if any(not p.is_relative_to(w.ROOT) or p.suffix.lower() not in ('.jpg', '.jpeg', '.png') for p in images):
        raise ValueError('Select project PNG or JPEG images')
    path = w.OUT / 'art-reviews' / (ticket + '.json')
    sources = {str(p.relative_to(w.ROOT)): digest(p) for p in images}
    if path.is_file():
        prior = w.read(path)
        if prior['images'] != sources or prior['prompt'] != prompt:
            raise ValueError('Use a new ticket for a revised review')
        if not prior['error']:
            return prior
    if (w.OUT/'desktop'/'enabled').is_file():
        from desktop_inbox import queue
        phase=queue(ticket,'review',prompt,images=sources)
        return dict(ticket=ticket,phase=phase,answer='待桌面 Claude 回执 · '+phase,error=True)
    entry, _ = quota_policy('claude')
    if (w.OUT / 'PAUSE').exists() or entry.get('needsResetTime') or entry.get('waitUntil', 0) > time.time():
        raise RuntimeError('Claude dispatch is paused or waiting for quota')
    model = w.OPUS if entry.get('opusUntil', 0) > time.time() else w.FABLE
    result = claude_run(prompt, model, review_images=images)
    if not result['error'] and (result['session'] != w.ART_REVIEW_SESSION or result['model'] != model or not result['answer'].strip()):
        raise RuntimeError('Review reply lacks expected session, model or content')
    w.write(path, dict(result, at=w.stamp(), ticket=ticket, images=sources, prompt=prompt))
    if result['error']:
        rejected = next((r for r in reversed(result['rates']) if r.get('status') == 'rejected'), {})
        if rejected:
            quota_rejected('claude', model, rejected.get('rateLimitType') or result['answer'],
                           w.deadline(rejected.get('resetsAt') or result['answer']))
        raise RuntimeError(result['answer'])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('ticket')
    parser.add_argument('prompt')
    parser.add_argument('images', nargs='+', type=Path)
    args = parser.parse_args()
    result=review(args.ticket,args.prompt,args.images)
    print(result['answer'])
    if result['error']:raise SystemExit(2)
