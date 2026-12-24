# pyre-strict
import re

import polars as pl

# Texts are matched too, because they can have the same words. A name is before an operator.
_TEXT_OR_NAME: re.Pattern[str] = re.compile(
    r"""'[^']*'|"[^"]*"|\b(?!(?:AND|OR|NOT|TRUE|FALSE|NULL)\b)([A-Z_]\w*)\b"""
    r"""(?=\s*[=<>!]|\s+(?:NOT\s+)?(?:IN|IS|LIKE|ILIKE|BETWEEN)\b)""",
    flags=re.IGNORECASE,
)


def filter_to_expr(filter_str: str) -> pl.Expr:
    """
    Convert a SQL filter to a Polars expression.

    Since Polars 2, columns with the name of a SQL keyword, such as GROUP or ORDER, are an
    error if they are not quoted. Only filters with such an error are changed.
    """
    try:
        return pl.sql_expr(filter_str)
    except (pl.exceptions.SQLInterfaceError, pl.exceptions.SQLSyntaxError):
        quoted = _TEXT_OR_NAME.sub(lambda m: f'"{m[1]}"' if m[1] else m[0], filter_str)
        if quoted == filter_str:
            raise
        return pl.sql_expr(quoted)


def apply_common_filters(
    population: pl.DataFrame,
    observation: pl.DataFrame | None,
    population_filter: str | None,
    observation_filter: str | None,
    parameter_filter: str | None = None,
) -> tuple[pl.DataFrame, pl.DataFrame | None]:
    """
    Apply standard population, observation, and parameter filters.

    Returns:
        Tuple of (filtered_population, filtered_observation_pre_id_match)
    """
    # Apply population filter
    if population_filter:
        population_filtered = population.filter(filter_to_expr(population_filter))
    else:
        population_filtered = population

    # Apply observation filter
    observation_filtered = observation
    if observation_filter and observation_filtered is not None:
        observation_filtered = observation_filtered.filter(filter_to_expr(observation_filter))

    # Apply parameter filter
    if parameter_filter and observation_filtered is not None:
        observation_filtered = observation_filtered.filter(filter_to_expr(parameter_filter))

    return population_filtered, observation_filtered
