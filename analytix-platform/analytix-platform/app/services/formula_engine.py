import operator
import logging

logger = logging.getLogger(__name__)

OPERATORS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
}

AGGREGATIONS = {"sum", "avg", "min", "max", "count"}


class FormulaError(Exception):
    pass


def apply_formula(dataframe, formula_config):
    output_col = formula_config.get("output_column")
    formula_type = formula_config.get("type")

    if not output_col or not formula_type:
        raise FormulaError("Formula config must include output_column and type")

    if formula_type == "arithmetic":
        col_a = formula_config.get("column_a")
        col_b = formula_config.get("column_b")
        op = formula_config.get("operator")

        if col_a not in dataframe.columns or col_b not in dataframe.columns:
            raise FormulaError("Referenced column not found in dataset")
        if op not in OPERATORS:
            raise FormulaError(f"Unsupported operator: {op}")

        dataframe[output_col] = OPERATORS[op](dataframe[col_a], dataframe[col_b])

    elif formula_type == "aggregation":
        source_col = formula_config.get("source_column")
        agg_func = formula_config.get("function")
        group_by = formula_config.get("group_by")

        if agg_func not in AGGREGATIONS:
            raise FormulaError(f"Unsupported aggregation: {agg_func}")

        if group_by:
            grouped = dataframe.groupby(group_by)[source_col].agg(agg_func)
            dataframe = dataframe.merge(
                grouped.rename(output_col), left_on=group_by, right_index=True, how="left"
            )
        else:
            dataframe[output_col] = dataframe[source_col].agg(agg_func)

    elif formula_type == "conditional":
        condition_col = formula_config.get("condition_column")
        threshold = formula_config.get("threshold")
        true_val = formula_config.get("true_value")
        false_val = formula_config.get("false_value")

        if condition_col not in dataframe.columns:
            raise FormulaError("Condition column not found")

        dataframe[output_col] = dataframe[condition_col].apply(
            lambda x: true_val if x > threshold else false_val
        )

    else:
        raise FormulaError(f"Unknown formula type: {formula_type}")

    return dataframe
