using System.Globalization;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace SupplierOrders.Api.Common;

/// <summary>Reads and writes dates strictly as YYYY-MM-DD, with a clear error otherwise.</summary>
public sealed class StrictDateOnlyConverter : JsonConverter<DateOnly>
{
    private const string Format = "yyyy-MM-dd";

    public override DateOnly Read(ref Utf8JsonReader reader, Type typeToConvert, JsonSerializerOptions options)
    {
        if (reader.TokenType == JsonTokenType.String &&
            DateOnly.TryParseExact(reader.GetString(), Format, CultureInfo.InvariantCulture, DateTimeStyles.None, out var date))
            return date;

        throw new JsonException("Date must be a valid date in YYYY-MM-DD format.");
    }

    public override void Write(Utf8JsonWriter writer, DateOnly value, JsonSerializerOptions options)
        => writer.WriteStringValue(value.ToString(Format, CultureInfo.InvariantCulture));
}
