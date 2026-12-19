namespace SupplierOrders.Api.Domain;

public class Supplier
{
    public Supplier(int id, string name) => (Id, Name) = (id, name);

    public int Id { get; private set; }
    public string Name { get; private set; }
}
