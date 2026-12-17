schema = {
    "type": "object",

    "properties": {

        "operation": {
            "type": "string",
            "enum": [
                "groupby",
                "filter",
                "sort",
                "aggregate",
                "describe"
            ]
        },

        "group_by": {
            "type": ["string", "null"]
        },

        "value": {
            "type": ["string", "null"]
        },

        "aggregation": {
            "type": ["string", "null"],
            "enum": [
                "sum",
                "mean",
                "count",
                "min",
                "max",
                "median",
                None
            ]
        },

        "filter_column": {
            "type": ["string", "null"]
        },

        "filter_value": {
            "type": ["string", "number", "null"]
        },

        "visualization": {
            "type": ["string", "null"],
            "enum": [
                "bar",
                "line",
                "pie",
                "scatter",
                "histogram",
                None
            ]
        }
    },

    "required": [
        "operation",
        "group_by",
        "value",
        "aggregation",
        "filter_column",
        "filter_value",
        "visualization"
    ],

    "additionalProperties": False
}