"""Keep the portal's verification dialog below its external human popup.

The portal's current CDK defaults to the browser popover top layer. Its own
verification dialog can therefore cover a provider popup outside that layer.
Only the E-REDES dialog's presentation changes here: no provider DOM, input,
answer, token, network request, browser detection flag or verification result.
"""

from energy.eredes.auth_probe import BASE


class PortalLoginRenewed(Exception):
    """The owner renewed login; restart normal navigation with fresh UI state."""

PORTAL_DIALOG_LAYOUT = r"""() => {
    let adjusted = 0;
    for (const host of document.querySelectorAll('.cdk-overlay-popover[popover]')) {
        if (!host.matches(':popover-open')) continue;
        const anchor = [...host.querySelectorAll('iframe')].some(frame => {
            try {
                const url = new URL(frame.src, location.href);
                const rect = frame.getBoundingClientRect();
                return ['www.google.com', 'www.recaptcha.net'].includes(url.hostname) &&
                    /^\/recaptcha\/(?:api2|enterprise)\/anchor$/.test(url.pathname) &&
                    rect.width > 100 && rect.height > 20;
            } catch { return false; }
        });
        if (!anchor) continue;
        const display = getComputedStyle(host).display;
        // Use the ordinary CDK stacking model, keeping the same dialog,
        // mounted provider iframe and all validation handlers intact.
        host.removeAttribute('popover');
        host.style.display = display === 'none' ? 'block' : display;
        host.style.zIndex = '1000';
        const container = host.closest('.cdk-overlay-container');
        if (container) container.style.zIndex = '1000';
        host.dataset.eredesLayoutCompatibility = 'classic-overlay';
        adjusted++;
    }
    return adjusted;
}"""


def maintain_portal_layout(page):
    if not page.url.startswith(BASE + "/"):
        return 0
    return page.evaluate(PORTAL_DIALOG_LAYOUT)


def smoke(page):
    """Offline overlapping divs, not an actual challenge or provider request."""
    page.route("**/*", lambda route: route.abort())
    page.set_content('''<style>
      body {margin:0}
      .cdk-overlay-container {position:fixed;inset:0;pointer-events:none;z-index:100003}
      .cdk-overlay-popover {position:fixed;inset:0;margin:0;padding:0;border:0;
        width:100vw;height:100vh;background:transparent;pointer-events:none}
      #portal-box,#external-popup {position:absolute;left:200px;top:100px;
        width:400px;height:300px;pointer-events:auto;background:white}
      #external-popup {z-index:2000000000;background:green}
    </style><div class="cdk-overlay-container"><div class="cdk-overlay-popover" popover="manual">
      <div id="portal-box"><iframe id="fixture-anchor" width="304" height="78"
        src="https://www.google.com/recaptcha/api2/anchor?synthetic-offline-fixture"></iframe></div>
    </div></div><div id="external-popup">Offline external popup fixture</div>''')
    page.evaluate("document.querySelector('[popover]').showPopover()")
    original = page.locator("#fixture-anchor").get_attribute("src")
    assert maintain_portal_layout(page) == 0  # Never alter another origin.
    assert page.evaluate("document.elementFromPoint(500, 350).id") == "portal-box"
    assert page.evaluate(PORTAL_DIALOG_LAYOUT) == 1
    assert page.evaluate("document.elementFromPoint(500, 350).id") == "external-popup"
    assert page.locator("#fixture-anchor").get_attribute("src") == original
    assert page.locator("#portal-box #fixture-anchor").count() == 1
    assert page.evaluate(PORTAL_DIALOG_LAYOUT) == 0  # Idempotent presentation.

