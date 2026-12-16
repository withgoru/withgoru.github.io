// Only send predefined categories and public content paths to the existing GTM data layer.
(() => {
    const page = document.currentScript.dataset;
    const dataLayer = window.dataLayer = window.dataLayer || [];
    const providers = {
        ai: ['chatgpt.com', 'chat.openai.com', 'perplexity.ai', 'claude.ai',
            'gemini.google.com', 'copilot.microsoft.com', 'grok.com', 'chat.deepseek.com'],
        search: ['google.com', 'google.co.kr', 'search.naver.com', 'bing.com',
            'duckduckgo.com', 'search.daum.net', 'search.yahoo.com']
    };

    function referral() {
        if (!document.referrer) return ['unknown', 'unknown'];
        const url = new URL(document.referrer);
        if (url.origin === location.origin) return ['internal', 'internal'];
        for (const [channel, domains] of Object.entries(providers)) {
            const source = domains.find(domain => url.hostname === domain ||
                url.hostname === 'www.' + domain ||
                (channel === 'ai' && url.hostname.endsWith('.' + domain)));
            if (source) return [channel, source];
        }
        return ['other', 'other'];
    }

    const [channel, source] = referral();
    function emit(event, extra = {}) {
        dataLayer.push({
            event,
            content_path: page.path,
            content_type: page.kind,
            content_series: page.series || 'none',
            referral_group: channel,
            referral_source: source,
            ...extra
        });
    }

    emit('blog_content_view');

    const answer = document.querySelector('.post-content > h2#answer + p');
    if (answer && 'IntersectionObserver' in window) {
        let visible = false;
        let timer;
        const check = () => {
            clearTimeout(timer);
            if (!visible || document.visibilityState !== 'visible') return;
            timer = setTimeout(() => {
                observer.disconnect();
                document.removeEventListener('visibilitychange', check);
                emit('blog_answer_view');
            }, 1000);
        };
        const observer = new IntersectionObserver(([entry]) => {
            visible = entry.intersectionRatio >= 0.5;
            check();
        }, { threshold: 0.5 });
        document.addEventListener('visibilitychange', check);
        observer.observe(answer);
    }

    document.addEventListener('click', event => {
        const link = event.target.closest('a[href]');
        if (!link) return;
        const url = new URL(link.href, location.href);
        if (!['https:', 'http:'].includes(url.protocol)) return;
        if (url.origin !== location.origin) {
            if (link.closest('.post-content')) emit('blog_link_click', { link_kind: 'reference' });
            return;
        }
        const kind = link.closest('.related-posts') ? 'related'
            : link.closest('.series-reading, .series-guide, .series-overview, .series-shortcuts') ? 'series'
            : link.closest('.paginav') ? 'neighbor'
            : link.closest('#TableOfContents') && url.hash === '#answer' ? 'answer'
            : null;
        if (kind) emit('blog_link_click', { link_kind: kind });
    });
})();
