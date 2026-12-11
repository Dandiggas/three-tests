//! Old against new (a differential test, also called a parity test) in Rust.
//! The old function is the answer key. Run: `cargo test`

/// The old code. Do not edit it during the rewrite.
pub mod legacy {
    pub fn parse_amount(text: &str) -> Result<i64, String> {
        let t = text.trim().replace('£', "").replace(',', "");
        if t.is_empty() {
            return Ok(0);
        }
        let (neg, t) = match t.strip_prefix('-') {
            Some(rest) => (true, rest.to_string()),
            None => (false, t),
        };
        let (whole, frac) = match t.split_once('.') {
            Some((w, f)) => (w.to_string(), format!("{f}00")),
            None => (t, "00".to_string()),
        };
        let frac: String = frac.chars().take(2).collect();
        let whole = if whole.is_empty() { "0".to_string() } else { whole };
        let w: i64 = whole.parse().map_err(|_| "bad whole".to_string())?;
        let f: i64 = frac.parse().map_err(|_| "bad fraction".to_string())?;
        let pence = w * 100 + f;
        Ok(if neg { -pence } else { pence })
    }
}

/// The rewrite under test.
pub mod pricing {
    pub fn parse_amount(text: &str) -> Result<i64, String> {
        let cleaned: String = text.trim().chars().filter(|c| *c != '£' && *c != ',').collect();
        if cleaned.is_empty() {
            return Ok(0);
        }
        let (sign, digits) = match cleaned.strip_prefix('-') {
            Some(rest) => (-1, rest),
            None => (1, cleaned.as_str()),
        };
        let (whole, fraction) = digits.split_once('.').unwrap_or((digits, ""));
        let whole = if whole.is_empty() { "0" } else { whole };
        // Extra decimals are cut off, not rounded. Other teams depend on that.
        let fraction: String = format!("{fraction}00").chars().take(2).collect();
        let pounds: i64 = whole.parse().map_err(|_| "bad whole".to_string())?;
        let pence: i64 = fraction.parse().map_err(|_| "bad fraction".to_string())?;
        Ok(sign * (pounds * 100 + pence))
    }
}

#[cfg(test)]
mod parity {
    use super::{legacy, pricing};
    use proptest::prelude::*;
    use proptest::strategy::ValueTree;
    use proptest::test_runner::{Config, TestRunner};

    /// Inputs built from the shape of real amounts, plus near-misses.
    /// Weights: 3 valid inputs for each near-miss, so most inputs reach real logic.
    fn amount() -> impl Strategy<Value = String> {
        prop_oneof![
            3 => " ?-?£?[0-9]{1,7}(\\.[0-9]{0,4})? ?",
            1 => "[0-9.,£ +-]{0,10}",
        ]
    }

    proptest! {
        #![proptest_config(ProptestConfig::with_cases(2000))]

        #[test]
        fn new_matches_old(text in amount()) {
            // Error text is not compared: only "value or error" and the value.
            let old = legacy::parse_amount(&text).ok();
            let new = pricing::parse_amount(&text).ok();
            prop_assert_eq!(old, new, "input {:?}", text);
        }
    }

    /// Reach: most inputs must return a value. Two sides that both fail "match".
    #[test]
    fn inputs_reach_the_real_logic() {
        let mut runner = TestRunner::new(Config { failure_persistence: None, ..Config::default() });
        let (mut values, mut total) = (0u32, 0u32);
        for _ in 0..1000 {
            let text = amount().new_tree(&mut runner).unwrap().current();
            total += 1;
            values += legacy::parse_amount(&text).is_ok() as u32;
        }
        println!("reach parse_amount: {values} of {total} returned a value");
        assert!(values * 2 >= total, "most inputs only reach the error path");
    }

    /// Plant one small bug. The check must go red, or the check is worthless.
    #[test]
    fn the_check_can_fail() {
        // Bug: rounds the third decimal up where the old code cuts it off.
        fn planted_bug(text: &str) -> Option<i64> {
            let value = pricing::parse_amount(text).ok()?;
            let third = text.trim().split_once('.').and_then(|(_, f)| f.chars().nth(2));
            Some(if matches!(third, Some('5'..='9')) { value + 1 } else { value })
        }
        let mut runner = TestRunner::new(Config { failure_persistence: None, ..Config::default() });
        let result = runner.run(&amount(), |text| {
            prop_assert_eq!(legacy::parse_amount(&text).ok(), planted_bug(&text));
            Ok(())
        });
        assert!(result.is_err(), "the planted bug was not caught");
    }
}
