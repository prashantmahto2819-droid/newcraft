//! Help → community and project links (the Tulika GitHub Discussions, website, this app's page and its
//! GitHub repository). The commands return the URL; the frontend opens it.

use serde_json::{Value, json};

use super::{CommandSpec, Result, always, cmd};

/// The app's id on github.com/prashantmahto2819-droid/newcraft and GitHub.
pub const APP_ID: &str = "vectorcraft";
pub const DISCORD_URL: &str = "https://tulika.vividbrandify.com/#/learn";
pub const WEBSITE_URL: &str = "https://tulika.vividbrandify.com";

/// This app's page on the website.
pub fn app_page_url() -> String {
    // Tulika: the site has no per-app pages; the dashboard opens every app.
    let _ = APP_ID;
    WEBSITE_URL.to_string()
}

/// This app's source repository.
pub fn github_url() -> String {
    "https://github.com/prashantmahto2819-droid/newcraft".to_string()
}

pub fn specs() -> Vec<CommandSpec> {
    vec![
        cmd!(query "help.discord", "Tulika Help & Tutorials", ["Help"], None, "{} → {url} the Tulika Help Center", always, |_, _| url(DISCORD_URL.into())),
        cmd!(query "help.website", "Tulika Website", ["Help"], None, "{} → {url}", always, |_, _| url(WEBSITE_URL.into())),
        cmd!(query "help.appPage", "Tulika Vector on github.com/prashantmahto2819-droid/newcraft", ["Help"], None, "{} → {url} this app's page", always, |_, _| url(app_page_url())),
        cmd!(query "help.github", "Tulika Vector on GitHub", ["Help"], None, "{} → {url} source code, issues and releases", always, |_, _| url(github_url())),
        cmd!(query "help.links", "Links", [], None, "{} → {discord, website, appPage, github}", always, |_, _| {
            Ok(json!({ "discord": DISCORD_URL, "website": WEBSITE_URL, "appPage": app_page_url(), "github": github_url() }))
        }),
    ]
}

fn url(u: String) -> Result<Value> {
    Ok(json!({ "url": u }))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Session;

    #[test]
    fn links() {
        let mut s = Session::new();
        assert_eq!(s.execute("help.discord", &json!({})).unwrap()["url"], "https://tulika.vividbrandify.com/#/learn");
        assert_eq!(s.execute("help.appPage", &json!({})).unwrap()["url"], "https://github.com/prashantmahto2819-droid/newcraft/tree/main/apps/vector");
        assert_eq!(s.execute("help.github", &json!({})).unwrap()["url"], "https://github.com/storytold/vectorcraft");
        assert_eq!(s.execute("help.links", &json!({})).unwrap()["website"], "https://github.com/prashantmahto2819-droid/newcraft");
    }
}
